# SPDX-License-Identifier: MIT
"""Record official Horizons checks for M3 and the carried-over solar-origin convention."""
import argparse
from datetime import datetime, timezone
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
from horizons_positions import sample, reference

SOURCE = ROOT / 'tests/references/horizons-m3.json'
SITES = ((0, 0), (27.15, 78), (-33.9, 151.2), (66.56, 25), (-66.56, -25),
         (80, -40), (-80, 40), (89, 10), (-89, -10))


def queries():
    existing = [json.loads(line) for line in (ROOT / 'tests/vectors/m2-pipeline-reference.jsonl').read_text().splitlines()]
    for body, identifier in (('mercury', 1), ('venus', 2), ('mars', 4)):
        dates = sorted({row['input']['ut_jd'] for row in existing
                        if row['input']['body'] == body and row['conventions']['origin'] == 'heliocentric'})
        parameters = {'COMMAND': str(identifier), 'CENTER': '500@10', 'TLIST': ' '.join(repr(v) for v in dates),
                      'QUANTITIES': '20,30,45,49'}
        yield f'heliocentric-{body}', parameters, {'body': body, 'origin': 'heliocentric'}
    dates = [CalendarDate(year, month, 21, hour).to_julian_date().value
             for year in (1900, 2000, 2025) for month in (3, 6, 9, 12) for hour in (0, 8, 16)]
    for latitude, longitude in SITES:
        parameters = {'COMMAND': '10', 'CENTER': 'coord@399', 'COORD_TYPE': 'GEODETIC',
                      'SITE_COORD': f'{longitude},{latitude},0', 'TLIST': ' '.join(repr(v) for v in dates),
                      'QUANTITIES': '7,30,49'}
        yield f'sidereal-{latitude}-{longitude}', parameters, {'latitude': latitude, 'longitude': longitude}


def fetch():
    records = json.loads(SOURCE.read_text()) if SOURCE.exists() else []
    present = {record['id'] for record in records}
    for identifier, extra, metadata in queries():
        if identifier in present:
            continue
        parameters = {'format': 'json', 'MAKE_EPHEM': 'YES', 'EPHEM_TYPE': 'OBSERVER',
                      'CSV_FORMAT': 'YES', 'ANG_FORMAT': 'DEG', 'EXTRA_PREC': 'YES',
                      'CAL_FORMAT': 'JD', 'REF_SYSTEM': 'ICRF', **extra}
        encoded = {key: value if key == 'format' else "'"+value+"'" for key, value in parameters.items()}
        url = 'https://ssd.jpl.nasa.gov/api/horizons.api?' + urllib.parse.urlencode(encoded)
        response = json.load(urllib.request.urlopen(url, timeout=90))
        if 'error' in response or '$$SOE' not in response.get('result', ''):
            raise ValueError(response)
        records.append({'id': identifier, **metadata, 'url': url, 'parameters': parameters,
                        'retrieved_utc': datetime.now(timezone.utc).isoformat(), 'response': response,
                        'sha256': hashlib.sha256(response['result'].encode()).hexdigest()})
        SOURCE.write_text(json.dumps(records, indent=2)+'\n')
        print(f'Recorded {identifier}', flush=True)


def fetch_basis():
    records = json.loads(SOURCE.read_text())
    if any(record['id'] == 'earth-equator-basis' for record in records):
        return
    record = next(row for row in records if row['id'] == 'sidereal-0-0')
    lines = record['response']['result'].split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()
    instants = []
    for line, date in zip(lines, record['parameters']['TLIST'].split()):
        fields = [value.strip() for value in line.split(',')]
        instants.append(sample(['', '', '', '', '', fields[4], '', '', fields[5]], date))
    parameters = {'format': 'json', 'COMMAND': '399', 'CENTER': 'coord@399',
        'COORD_TYPE': 'GEODETIC', 'SITE_COORD': '0,0,0', 'MAKE_EPHEM': 'YES',
        'EPHEM_TYPE': 'VECTORS', 'TLIST': ' '.join(format(t.tdb.value, '.12f') for t in instants),
        'REF_SYSTEM': 'ICRF', 'REF_PLANE': 'FRAME', 'VEC_CORR': 'NONE', 'VEC_TABLE': '2',
        'OUT_UNITS': 'KM-S', 'CSV_FORMAT': 'YES'}
    url = 'https://ssd.jpl.nasa.gov/api/horizons.api?' + urllib.parse.urlencode({
        key: value if key == 'format' else "'"+value+"'" for key, value in parameters.items()})
    response = json.load(urllib.request.urlopen(url, timeout=90))
    if 'error' in response or '$$SOE' not in response.get('result', ''):
        raise ValueError(response)
    records.append({'id': 'earth-equator-basis', 'url': url, 'parameters': parameters,
        'retrieved_utc': datetime.now(timezone.utc).isoformat(), 'response': response,
        'sha256': hashlib.sha256(response['result'].encode()).hexdigest(),
        'ut_inputs': [{'day_number': t.ut.day_number, 'hour': t.ut.hour} for t in instants],
        'delta_t_seconds': [t.delta_t_seconds for t in instants]})
    SOURCE.write_text(json.dumps(records, indent=2)+'\n')


def roots(function):
    """Independent numeric intersection search on a full circle."""
    result = []
    for index in range(24):
        low, high = index*math.pi/12, (index+1)*math.pi/12
        left, right = function(low), function(high)
        if left*right > 0:
            continue
        for _ in range(60):
            middle = (low+high)/2
            value = function(middle)
            if left*value <= 0:
                high = middle
            else:
                low, left = middle, value
        result.append((low+high)/2)
    return result


def extract_orientation(record):
    import erfa
    import numpy as np
    sidereal_rows, angle_rows = [], []
    lines = record['response']['result'].split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()
    if not len(lines) == len(record['ut_inputs']) == len(record['delta_t_seconds']) == len(record['parameters']['TLIST'].split()):
        raise ValueError('orientation query row count mismatch')
    for index, line in enumerate(lines):
        fields = [value.strip() for value in line.split(',')]
        instant = Instant(JulianDate(**record['ut_inputs'][index]), ConstantDeltaT(record['delta_t_seconds'][index]))
        # Earth relative to its equatorial site: reverse for the site vector.
        site = -np.array([float(value) for value in fields[2:5]])
        equatorial = erfa.pnm06a(*instant.tt.parts) @ site
        greenwich = (math.atan2(equatorial[1], equatorial[0]) * (12/math.pi)) % 24
        epsilon = float(erfa.obl06(*instant.tt.parts) + erfa.nut06a(*instant.tt.parts)[1])
        for latitude, longitude in SITES:
            hours = (greenwich + (longitude % 360)/15) % 24
            theta, phi = math.radians(hours*15), math.radians(latitude)
            def equatorial_direction(angle):
                return math.cos(angle), math.sin(angle)*math.cos(epsilon), math.sin(angle)*math.sin(epsilon)
            def coordinates(angle):
                x, y, z = equatorial_direction(angle)
                return math.atan2(y, x), math.atan2(z, math.sqrt(x*x+y*y))
            def horizon(angle):
                ra, dec = coordinates(angle)
                return float(erfa.hd2ae(theta-ra, dec, phi)[1])
            ascendant = next(angle for angle in roots(horizon)
                if 0 < erfa.hd2ae(theta-coordinates(angle)[0], coordinates(angle)[1], phi)[0] < math.pi)
            mc = next(angle for angle in roots(lambda a: math.sin(coordinates(a)[0]-theta))
                      if math.cos(coordinates(angle)[0]-theta) > 0)
            ascendant, mc = math.degrees(ascendant) % 360, math.degrees(mc) % 360
            source = {'record': 'tests/references/horizons-m3.json', 'query_id': record['id'],
                'sha256': record['sha256'], 'line': line, 'requested_tdb_jd': record['parameters']['TLIST'].split()[index],
                'frame_conversion': 'projected equatorial site vector rotated by ERFA pnm06a; polar motion first-order removed by equatorial site',
                'angle_geometry': 'independent bisection of ERFA hd2ae altitude and upper-meridian hour angle'}
            base = {'id': f'jpl-orientation-{index}-{latitude}-{longitude}', 'validation_set': 'truth',
                'input': {'ut_jd': record['ut_inputs'][index], 'longitude': longitude},
                'conventions': {'delta_t_model': {'kind': 'constant', 'seconds': instant.delta_t_seconds}}, 'source': source}
            sidereal_rows.append({**base, 'fn': 'sidereal_time', 'input': {**base['input'], 'kind': 'apparent'},
                                  'expect': {'hours': hours}})
            angle_rows.append({**base, 'id': base['id']+'-angles', 'fn': 'angles',
                'input': {**base['input'], 'latitude': latitude},
                'expect': {'ascendant': ascendant, 'mc': mc, 'armc': hours*15,
                    'whole_sign_cusps': [(math.floor(ascendant/30)*30+30*k) % 360 for k in range(12)]}})
    for name, rows in (('m3-sidereal-horizons', sidereal_rows), ('m3-angles-horizons', angle_rows)):
        (ROOT / f'tests/vectors/{name}.jsonl').write_text(''.join(json.dumps(row, separators=(',', ':'))+'\n' for row in rows))
        print(name, len(rows))


def extract():
    rows = []
    for record in json.loads(SOURCE.read_text()):
        result = record['response']['result']
        if hashlib.sha256(result.encode()).hexdigest() != record['sha256']:
            raise ValueError('recorded Horizons response hash mismatch')
        if record['id'] == 'earth-equator-basis':
            extract_orientation(record)
            continue
        lines = result.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()
        dates = record['parameters']['TLIST'].split()
        if len(lines) != len(dates):
            raise ValueError('Horizons row count mismatch')
        for index, (line, date) in enumerate(zip(lines, dates)):
            fields = [value.strip() for value in line.split(',')]
            source = {'record': 'tests/references/horizons-m3.json', 'query_id': record['id'],
                      'url': record['url'], 'sha256': record['sha256'], 'line': line, 'requested_jd': date}
            if record['id'].startswith('heliocentric'):
                instant = sample(fields, date)
                expected = reference(fields, instant, 'ecliptic', 'true_of_date', True)
                rows.append({'id': f"m3-{record['id']}-{index}", 'fn': 'position', 'validation_set': 'truth',
                    'input': {'body': record['body'], 'ut_jd': {'day_number': instant.ut.day_number, 'hour': instant.ut.hour}},
                    'expect': {'longitude': expected[0], 'latitude': expected[1], 'distance': expected[2]},
                    'conventions': {'origin': 'heliocentric', 'frame': 'ecliptic', 'equinox': 'true_of_date',
                        'delta_t_model': {'kind': 'constant', 'seconds': instant.delta_t_seconds},
                        'absolute_tolerances': {'distance': 1e-7}},
                    'source': {**source, 'frame_conversion': 'IAU 2006 ecm06 plus longitude nutation from apparent ICRF; Horizons DE441'}})
            else:
                # Reuse the independently documented TDB-UT and DUT1 extraction.
                mapped = ['', '', '', '', '', fields[4], '', '', fields[5]]
                instant = sample(mapped, date)
                rows.append({'id': f"m3-{record['id']}-{index}", 'fn': 'sidereal_time',
                    'comparison': 'native IAU76/80 and EOP diagnostic only; outside M3 acceptance convention',
                    'input': {'ut_jd': {'day_number': instant.ut.day_number, 'hour': instant.ut.hour},
                              'kind': 'apparent', 'longitude': record['longitude']},
                    'expect': {'hours': float(fields[3])},
                    'conventions': {'delta_t_model': {'kind': 'constant', 'seconds': instant.delta_t_seconds}},
                    'source': {**source, 'latitude': record['latitude'], 'frame': 'native Horizons IAU76/80 + EOP'}})
    for name, function in (('vectors/m3-heliocentric-horizons', 'position'), ('references/m3-native-sidereal', 'sidereal_time')):
        selected = [row for row in rows if row['fn'] == function]
        (ROOT / f'tests/{name}.jsonl').write_text(''.join(json.dumps(row, separators=(',', ':'))+'\n' for row in selected))
        print(name, len(selected))


def native_diagnostic():
    from nirayana import sidereal_time
    rows = [json.loads(line) for line in (ROOT/'tests/references/m3-native-sidereal.jsonl').read_text().splitlines()]
    lines = ['# Native Horizons local sidereal diagnostic', '',
        'These observations include Horizons IAU76/80 and Earth-orientation corrections.',
        'M3 specifies IAU 2006/2000A without polar motion, so this is a convention',
        'diagnostic, not an acceptance test. No offsets are fitted to these residuals.',
        'See M3-REPORT.md for the separate frame-aligned JPL vector comparison.', '',
        '| Latitude | Count | Max absolute difference (s) | P99 (s) | Count > 0.01 s |',
        '| ---: | ---: | ---: | ---: | ---: |']
    for latitude, _ in SITES:
        errors = []
        for row in rows:
            if row['source']['latitude'] != latitude:
                continue
            instant = Instant(JulianDate(**row['input']['ut_jd']), ConstantDeltaT(row['conventions']['delta_t_model']['seconds']))
            actual = sidereal_time(instant, longitude=row['input']['longitude'])
            errors.append(abs((actual-row['expect']['hours']+12) % 24-12)*3600)
        errors.sort()
        lines.append(f'| {latitude} | {len(errors)} | {max(errors):.12g} | {errors[math.ceil(.99*len(errors))-1]:.12g} | {sum(e > .01 for e in errors)} |')
    (ROOT/'docs/DIAGNOSTIC-M3-NATIVE.md').write_text('\n'.join(lines)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    if args.fetch:
        fetch()
        fetch_basis()
    extract()
    native_diagnostic()


if __name__ == '__main__':
    main()
