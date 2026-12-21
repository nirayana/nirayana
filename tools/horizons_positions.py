# SPDX-License-Identifier: MIT
"""Record JPL apparent ICRF directions and derive explicit IAU 2006 frame keys."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import sys
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'python'))
from nirayana import CalendarDate, ConstantDeltaT, Instant, JulianDate

BODIES = {'sun': 10, 'moon': 301, 'mercury': 1, 'venus': 2, 'mars': 4,
          'jupiter': 5, 'saturn': 6, 'uranus': 7, 'neptune': 8, 'pluto': 9}
YEARS = (1800, 1900, 1995, 2000, 2025, 2100, 2200)
SOURCE = ROOT / 'tests/references/horizons-positions.json'


def fetch():
    dates = []
    for year in YEARS:
        date = CalendarDate(year, 6, 1, 12).to_julian_date()
        dates.extend(f'{date.adding_seconds(offset).value:.12f}' for offset in (-60, 0, 60))
    records = []
    for origin, center in (('geocentric', 399), ('heliocentric', 10)):
        for body, identifier in BODIES.items():
            if identifier == center:
                continue
            parameters = {'format': 'json', 'COMMAND': str(identifier), 'CENTER': f'500@{center}',
                'MAKE_EPHEM': 'YES', 'EPHEM_TYPE': 'OBSERVER', 'TLIST': ' '.join(dates),
                'QUANTITIES': '20,30,45,49', 'CSV_FORMAT': 'YES', 'ANG_FORMAT': 'DEG',
                'EXTRA_PREC': 'YES', 'CAL_FORMAT': 'JD', 'REF_SYSTEM': 'ICRF'}
            encoded = {k: v if k == 'format' else "'"+v+"'" for k, v in parameters.items()}
            url = 'https://ssd.jpl.nasa.gov/api/horizons.api?' + urllib.parse.urlencode(encoded)
            response = json.load(urllib.request.urlopen(url, timeout=90))
            if 'error' in response or '$$SOE' not in response.get('result', ''):
                raise ValueError(response)
            result = response['result']
            records.append({'origin': origin, 'body': body, 'url': url, 'parameters': parameters,
                            'retrieved_utc': datetime.now(timezone.utc).isoformat(),
                            'sha256': hashlib.sha256(result.encode()).hexdigest(), 'response': response})
            print(f'Recorded {origin} {body}', flush=True)
    SOURCE.write_text(json.dumps(records, indent=2)+'\n')


def sample(fields, requested_jd):
    # The printed JD has fewer decimal places than the requested epoch.
    value = Decimal(requested_jd)
    day = int((value+Decimal('0.5')).to_integral_value(rounding='ROUND_FLOOR'))
    raw = JulianDate(day, float((value-Decimal(day)+Decimal('0.5'))*24))
    dut = 0.0 if fields[8] == 'n.a.' else float(fields[8])
    ut = raw.adding_seconds(dut)
    delta = float(fields[5])-dut
    for _ in range(2):
        delta = float(fields[5])-dut-Instant(ut, ConstantDeltaT(delta)).tdb_minus_tt_seconds
    return Instant(ut, ConstantDeltaT(delta))


def reference(fields, instant, frame, equinox, enabled):
    import erfa
    import numpy as np
    ra, dec = [math.radians(float(value)) for value in fields[6:8]]
    direction = np.array((math.cos(dec)*math.cos(ra), math.cos(dec)*math.sin(ra), math.sin(dec)))
    first, second = instant.tt.parts
    if enabled and frame == 'ecliptic':
        direction = erfa.ecm06(first, second) @ direction
        if equinox == 'true_of_date':
            angle = float(erfa.nut06a(first, second)[0])
            cosine, sine = math.cos(angle), math.sin(angle)
            direction = np.array((cosine*direction[0]-sine*direction[1],
                                  sine*direction[0]+cosine*direction[1], direction[2]))
    elif enabled:
        matrix = erfa.pnm06a(first, second) if equinox == 'true_of_date' else erfa.pmat06(first, second)
        direction = matrix @ direction
    longitude = math.degrees(math.atan2(direction[1], direction[0])) % 360.0
    latitude = math.degrees(math.atan2(direction[2], math.hypot(direction[0], direction[1])))
    return (longitude, latitude, float(fields[3]))


def extract():
    small, extended = [], []
    configurations = [('equatorial', 'true_of_date', False), ('equatorial', 'true_of_date', True),
                      ('equatorial', 'mean_of_date', True), ('ecliptic', 'true_of_date', True),
                      ('ecliptic', 'mean_of_date', True)]
    for record in json.loads(SOURCE.read_text()):
        result = record['response']['result']
        if hashlib.sha256(result.encode()).hexdigest() != record['sha256']:
            raise ValueError('recorded Horizons response hash mismatch')
        if 'DE441' not in result or 'RA_(ICRF-a-app)' not in result:
            raise ValueError('unexpected source solution or direction frame')
        lines = result.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()
        if len(lines) != len(YEARS)*3:
            raise ValueError('unexpected Horizons row count')
        for index, year in enumerate(YEARS):
            original = lines[index*3:index*3+3]
            fields = [[value.strip() for value in line.split(',')] for line in original]
            requested = record['parameters']['TLIST'].split()[index*3:index*3+3]
            instants = [sample(values, epoch) for values, epoch in zip(fields, requested)]
            for frame, equinox, enabled in configurations:
                values = [reference(value, instant, frame, equinox, enabled) for value, instant in zip(fields, instants)]
                minus, value, plus = values
                span = float(Decimal(requested[2])-Decimal(requested[0]))
                expected = dict(zip(('longitude', 'latitude', 'distance'), value))
                expected.update(longitude_speed=((plus[0]-minus[0]+180)%360-180)/span,
                                latitude_speed=(plus[1]-minus[1])/span, distance_speed=(plus[2]-minus[2])/span)
                instant = instants[1]
                row = {'id': f"horizons-{record['origin']}-{record['body']}-{year}-{frame}-{equinox}-{enabled}",
                       'fn': 'position', 'validation_set': 'truth',
                       'input': {'body': record['body'], 'ut_jd': {'day_number': instant.ut.day_number, 'hour': instant.ut.hour}},
                       'expect': expected, 'conventions': {'origin': record['origin'], 'frame': frame,
                           'equinox': equinox, 'precession_nutation': enabled, 'light_time': True,
                           'solar_deflection': True, 'aberration': True, 'planet_reference': 'barycenter',
                           'delta_t_model': {'kind': 'constant', 'seconds': instant.delta_t_seconds},
                           'absolute_tolerances': {'distance': 1e-7, 'latitude_speed': 1e-5, 'distance_speed': 1e-7}},
                       'source': {'url': record['url'], 'sha256': record['sha256'], 'lines': original, 'requested_jds': requested,
                           'record': 'tests/references/horizons-positions.json',
                           'frame_conversion': 'ERFA 2.0.1 ecm06 + longitude nutation, pnm06a or pmat06',
                           'ephemeris': 'DE441; Nirayana uses DE440',
                           'time_conversion': 'UT1 = printed UT + DUT1 after 1962; TT offset = TDB-UT minus DUT1 minus ERFA TDB-TT'}}
                (small if year in (1995, 2000, 2025) else extended).append(row)
    for suffix, rows in (('', small), ('-full', extended)):
        path = ROOT / f'tests/vectors/positions-horizons{suffix}.jsonl'
        path.write_text(''.join(json.dumps(row, separators=(',', ':'))+'\n' for row in rows))
        print(path.name, len(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    if args.fetch:
        fetch()
    extract()


if __name__ == '__main__':
    main()
