# SPDX-License-Identifier: MIT
"""Compare the TypeScript port with Python and reference ERFA on random inputs. Parity evidence, not accuracy."""
import argparse
from collections import defaultdict
from dataclasses import asdict
import json
import math
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'python'))
import erfa
from nirayana import (Ayanamsa, CalendarDate, ConstantDeltaT, DefaultDeltaT, EclipseOptions, Ephemeris, EventOptions,
                      Instant, JulianDate, Observer, Sidereal)
from nirayana.positions import PositionOptions

BODIES = ('sun', 'moon', 'mercury', 'venus', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto',
          'mean_node', 'true_node')
NAMES = ('lahiri', 'krishnamurti', 'raman', 'fagan_bradley', 'yukteshwar')
COORDINATES = ('longitude deg', 'latitude deg', 'distance au', 'longitude rate deg/day', 'latitude rate deg/day',
               'distance rate au/day')
FIELDS = {
    'spk': ('x km', 'y km', 'z km', 'vx km/s', 'vy km/s', 'vz km/s'),
    'position': COORDINATES,
    'ayanamsa': ('deg',),
    'orientation': ('mean obliquity deg', 'true obliquity deg', 'nutation longitude deg', 'nutation obliquity deg',
                    'apparent sidereal time h', 'mean sidereal time h'),
    'angles': ('ascendant deg', 'midheaven deg', 'armc deg') + ('cusp deg',)*12,
    'altitude': ('center deg', 'semidiameter deg', 'clearance deg'),
}
CIRCULAR = {('position', 0): 360, ('orientation', 4): 24, ('orientation', 5): 24,
            ('angles', 0): 360, ('angles', 1): 360, ('angles', 2): 360}

# Regression limits in the units printed. Event times are only solved to 1e-6 s.
LIMIT, EVENT_TIME_LIMIT = 1e-9, 1e-6
# Values and limit per translated ERFA routine, in radians or seconds. Twenty
# centuries from J2000 the Moon's mean anomaly is 3.4e10 arcseconds before
# reduction, where one rounding is 3.7e-11 radians.
ERFA = {'arguments': (13, 1e-10), 'nut00a': (2, 1e-14), 'nut06a': (2, 1e-14), 'pfw06': (4, 1e-14),
        'p06e pA': (1, 1e-14), 'fw2m': (9, 1e-14), 'era00': (1, 1e-11), 'gmst06': (1, 1e-11), 's06': (1, 1e-14),
        'gst06': (1, 1e-11), 'dtdb': (1, 1e-14), 'ab': (3, 1e-14), 'ld': (3, 1e-14)}


def workload(ephemeris, count):
    """Return deterministic pseudo-random cases inside the kernel's first interval."""
    rng = random.Random(20261221)
    start, end = (2451545+value/86400 for value in ephemeris.coverage.intervals[0])
    low, high = max(start, 2378497.0)+3, min(end, 2524593.0)-403  # 1800 to 2200

    def case(fn, model=None, **fields):
        return dict(fn=fn, day=int(rng.uniform(low, high)), hour=rng.uniform(0, 24), dt=model, **fields)

    def place():
        return dict(latitude=rng.uniform(-89, 89), longitude=rng.uniform(-180, 180))

    def zodiac():
        return rng.choice([None, dict(name=rng.choice(NAMES), convention=rng.choice(['mean_equinox', 'apparent']))])

    def direction():
        x, y, z = (rng.gauss(0, 1) for _ in range(3))
        return [value/math.sqrt(x*x+y*y+z*z) for value in (x, y, z)]

    def event_options():
        return dict(disc=rng.choice(['upper_limb', 'center']), refraction=rng.choice(['none', 'bennett', 'constant']),
                    pressure_hpa=rng.uniform(300, 1100), temperature_c=rng.uniform(-40, 40),
                    pressure_model=rng.choice(['fixed', 'standard_atmosphere']), horizon_degrees=rng.uniform(-2, 5),
                    horizon_dip=rng.random() < 0.5, constant_refraction_degrees=rng.uniform(0, 1),
                    earth_radius_m=rng.uniform(6.35e6, 6.38e6), earth_flattening=rng.uniform(0, 0.01),
                    rotation_radians_per_second=rng.uniform(7e-5, 7.5e-5), dip_radius_m=rng.uniform(6.3e6, 6.4e6),
                    sun_radius_km=rng.uniform(690000, 700000), moon_radius_km=rng.uniform(1730, 1745))

    def eclipse_options():
        return dict(shadow_enlargement=rng.choice(['danjon', 'chauvenet']), sun_radius_km=rng.uniform(650000, 750000),
                    earth_radius_km=rng.uniform(6300, 6450), earth_flattening=rng.uniform(0, 0.01),
                    moon_radius_km=rng.uniform(1650, 1800), moon_umbral_radius_km=rng.uniform(1650, 1800),
                    danjon_factor=rng.uniform(1, 1.05), chauvenet_factor=rng.uniform(1, 1.05),
                    lunar_mean_radius_factor=rng.uniform(0.99, 1), moon_longitude_offset_arcsec=rng.uniform(-10, 10),
                    moon_latitude_offset_arcsec=rng.uniform(-10, 10), scan_step_days=rng.choice([0.5, 1.0, 1.5]))

    cases = [dict(fn='defaults', day=2451545, hour=0, dt=None)]
    for _ in range(count):
        cases += [
            dict(fn='model', day=rng.choice([rng.randint(0, 2378497), rng.randint(2378497, 2461131),
                                             rng.randint(2461132, 2524593), rng.randint(2524593, 4000000)]),
                 hour=rng.uniform(0, 24), dt=None,
                 join=rng.choice([None, 'match_value_and_rate', 'match_endpoint', 'published_unshifted']),
                 start=rng.randint(2441715, 2458485)),
            case('altitude', body=rng.choice(['sun', 'moon']), elevation=rng.uniform(-400, 9000), options=event_options(),
                 **place()),
            dict(fn='erfa', day=rng.randint(1721426, 2817152), hour=rng.uniform(0, 24), dt=None,
                 site=[rng.uniform(-3, 3), rng.uniform(0, 6378), rng.uniform(-6357, 6357)], p=direction(), q=direction(),
                 v=[value*1e-4 for value in direction()], sun=rng.uniform(0.98, 1.02)),
            case('time'),
            case('time', rng.uniform(0, 100)),
            case('calendar', calendar=rng.choice(['gregorian', 'julian'])),
            case('spk', target=rng.choice([1, 2, 4, 5, 6, 7, 8, 9, 10, 301, 399]), center=rng.choice([0, 3, 10, 399])),
            case('ayanamsa', name=rng.choice(NAMES), nutation=rng.random() < 0.5),
            case('orientation', longitude=rng.uniform(-180, 180)),
            case('angles', zodiac=zodiac(), **place()),
            case('altitude', body=rng.choice(['sun', 'moon']), elevation=rng.uniform(0, 3000), **place()),
        ]
        for body in BODIES:
            origin = 'geocentric' if body.endswith('node') else rng.choice(['geocentric', 'heliocentric'])
            cases.append(case('position', body=body, origin=origin, zodiac=None, frame='equatorial', equinox='true_of_date'))
            cases.append(case('position', body=body, origin=origin, zodiac=zodiac(), frame='ecliptic',
                              equinox=rng.choice(['true_of_date', 'mean_of_date'])))
    for _ in range(max(1, count//10)):
        cases.append(case('series', body=rng.choice(['sun', 'moon']), days=8, elevation=rng.uniform(0, 3000), **place()))
        cases.append(case('eclipses', days=400))
        cases.append(case('eclipses', days=400, options=eclipse_options()))
    return cases


def zodiac_value(raw):
    if raw is None:
        return None
    return Sidereal(Ayanamsa(raw['name'], anchor_mode='reference_j2000'), raw['convention'])


def event(result):
    return [result.status, result.reason] + ([result.time.ut.day_number, result.time.ut.hour] if result.time else [])


def reference_erfa(item):
    date = (item['day']-0.5, item['hour']/24)
    ut = (date[0], date[1]-0.0007)
    t = ((date[0]-2451545)+date[1])/36525
    matrix = erfa.pnm06a(*date)
    x, y = erfa.bpn2xy(matrix)
    arguments = (erfa.fal03, erfa.falp03, erfa.faf03, erfa.fad03, erfa.faom03, erfa.fame03, erfa.fave03, erfa.fae03,
                 erfa.fama03, erfa.faju03, erfa.fasa03, erfa.faur03, erfa.fapa03)
    p, q, v, sun = item['p'], item['q'], item['v'], item['sun']
    values = [*(routine(t) for routine in arguments), *erfa.nut00a(*date), *erfa.nut06a(*date), *erfa.pfw06(*date),
              erfa.p06e(*date)[12], *matrix.flat, erfa.era00(*ut), erfa.gmst06(*ut, *date), erfa.s06(*date, x, y),
              erfa.gst06(*ut, *date, matrix), erfa.dtdb(*date, item['hour']/24, *item['site']),
              *erfa.ab(p, v, sun, math.sqrt(1-sum(value*value for value in v))), *erfa.ld(1.0, p, q, p, sun, 1e-6)]
    return [float(value) for value in values]


def evaluate(ephemeris, item):
    if item['fn'] == 'erfa':
        return reference_erfa(item)
    model = {} if item['dt'] is None else dict(delta_t=ConstantDeltaT(item['dt']))
    at = Instant(JulianDate(item['day'], item['hour']), **model)
    fn, options = item['fn'], item.get('options', {})
    if fn == 'defaults':
        return [asdict(options()) for options in (PositionOptions, EventOptions, EclipseOptions)]
    if fn == 'model':
        join = {} if item['join'] is None else dict(extrapolation_join=item['join'])
        model = DefaultDeltaT(observation_start=JulianDate(item['start']), **join)
        inverse = Instant.from_tt(at.ut, model).ut
        return [model.seconds(at.ut), model.regime(at.ut).value, model.extrapolation_join.value,
                inverse.day_number, inverse.hour]
    if fn == 'time':
        return [at.delta_t_seconds, at.tt.day_number, at.tt.hour, at.tdb.day_number, at.tdb.hour, at.tdb_minus_tt_seconds]
    if fn == 'calendar':
        date = at.ut.to_calendar(item['calendar'])
        back = CalendarDate(date.year, date.month, date.day, date.hour, date.calendar).to_julian_date()
        return [date.year, date.month, date.day, date.hour, date.day_of_week, back.day_number, back.hour]
    if fn == 'spk':
        state = ephemeris.state(item['target'], item['center'], at=at)
        return [float(value) for value in (*state.position, *state.velocity)]
    if fn == 'position':
        p = ephemeris.position(item['body'], at, zodiac=zodiac_value(item['zodiac']), frame=item['frame'],
                               origin=item['origin'], equinox=item['equinox'])
        return [p.longitude, p.latitude, p.distance, p.longitude_speed, p.latitude_speed, p.distance_speed]
    if fn == 'ayanamsa':
        return [Ayanamsa(item['name'], anchor_mode='reference_j2000', include_nutation=item['nutation']).degrees(at)]
    if fn == 'orientation':
        o = at.earth_orientation()
        return [o.mean_obliquity, o.true_obliquity, o.nutation_longitude, o.nutation_obliquity,
                at.sidereal_time(longitude=item['longitude']), at.sidereal_time(kind='mean')]
    if fn == 'angles':
        a = at.angles(latitude=item['latitude'], longitude=item['longitude'], zodiac=zodiac_value(item['zodiac']))
        return [a.ascendant, a.mc, a.armc, *a.whole_sign_cusps]
    observer = lambda: Observer(item['latitude'], item['longitude'], item['elevation'])
    if fn == 'altitude':
        return list(ephemeris.event_altitude(item['body'], at, observer(), EventOptions(**options)))
    if fn == 'series':
        return [event(value) for day in ephemeris.rise_set_series(item['body'], at, item['days'], observer())
                for value in (day.rise, day.set)]
    end = Instant(JulianDate(item['day']+item['days'], item['hour']), **model)
    return [[value.body, value.kind, value.time.tt.day_number, value.time.tt.hour]
            for value in ephemeris.eclipses(at, end, options=EclipseOptions(**options))]


def seconds(a, b):
    return abs((a[0]-b[0])*86400+(a[1]-b[1])*3600)


def compare(item, python, typescript):
    """Yield (quantity, absolute difference); None marks a discrete mismatch."""
    fn = item['fn']
    if len(python) != len(typescript):
        yield fn+' count', None
    elif fn == 'defaults':
        yield 'default options (exact)', 0.0 if python == typescript else None
    elif fn == 'model':
        yield 'delta T regime and join (exact)', 0.0 if python[1:3] == typescript[1:3] else None
        yield 'delta T model s', abs(python[0]-typescript[0])
        yield 'UT1 from TT s', seconds(python[3:], typescript[3:])
    elif fn == 'erfa':
        differences = [abs(a-b) for a, b in zip(python, typescript)]
        for name, (size, _) in ERFA.items():
            yield 'ERFA '+name, max(differences[:size])
            del differences[:size]
    elif fn == 'calendar':
        yield 'calendar (exact)', 0.0 if python == typescript else None
    elif fn == 'time':
        yield 'time delta T s', abs(python[0]-typescript[0])
        yield 'time TT s', seconds(python[1:3], typescript[1:3])
        yield 'time TDB s', seconds(python[3:5], typescript[3:5])
        yield 'time TDB-TT s', abs(python[5]-typescript[5])
    elif fn in ('series', 'eclipses'):
        label = 'rise/set' if fn == 'series' else 'eclipse'
        for a, b in zip(python, typescript):
            yield label+' status or type (exact)', 0.0 if a[:2] == b[:2] and len(a) == len(b) else None
            if len(a) == len(b) == 4:
                yield label+' time s', seconds(a[2:], b[2:])
    else:
        for index, (a, b) in enumerate(zip(python, typescript)):
            turn = CIRCULAR.get((fn, index))
            difference = abs(a-b)
            yield f'{fn} {FIELDS[fn][index]}', min(difference, turn-difference) if turn else difference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel', type=Path, default=ROOT/'tests/data/de440-test.bsp')
    parser.add_argument('--count', type=int, default=200)
    args = parser.parse_args()
    ephemeris = Ephemeris(args.kernel)
    cases = workload(ephemeris, args.count)
    probe = subprocess.run(['node', 'test/parityProbe.ts', str(args.kernel.resolve())], cwd=ROOT/'typescript',
                           input=json.dumps(cases), text=True, capture_output=True, check=False)
    if probe.returncode:
        raise SystemExit(probe.stderr)
    typescript = json.loads(probe.stdout)
    if len(typescript) != len(cases):
        raise SystemExit('missing TypeScript results')
    groups = defaultdict(list)
    for item, value in zip(cases, typescript):
        for quantity, difference in compare(item, evaluate(ephemeris, item), value):
            groups[quantity].append(difference)
    print(f'{len(cases)} cases on {args.kernel.name}\n')
    print('| Quantity | Values | Maximum absolute difference | Failures |\n| --- | ---: | ---: | ---: |')
    failures = 0
    for quantity, values in groups.items():
        limit = EVENT_TIME_LIMIT if quantity == 'rise/set time s' else LIMIT
        if quantity.startswith('ERFA '):
            limit = ERFA[quantity[5:]][1]
        failed = sum(value is None or not value <= limit for value in values)
        failures += failed
        print(f'| {quantity} | {len(values)} | {max((v for v in values if v is not None), default=0):.3g} | {failed} |')
    if failures:
        raise SystemExit(f'{failures} parity failures')


if __name__ == '__main__':
    main()
