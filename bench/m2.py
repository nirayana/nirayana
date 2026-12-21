# SPDX-License-Identifier: MIT
"""Measure actual apparent throughput and strict cross-language M2 agreement."""
import argparse
from dataclasses import astuple
import json
import math
import platform
from pathlib import Path
import subprocess
import sys
import time
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'python'))
sys.path.insert(0, str(ROOT / 'tools'))
from nirayana import Ayanamsa, ConstantDeltaT, Ephemeris, Instant, JulianDate, Sidereal
from validate_vectors import load_vectors, vector_instant


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT / 'tests/data/de440-test.bsp')
    parser.add_argument('--report', type=Path, default=ROOT / 'docs/VALIDATION-M2-PARITY.md')
    parser.add_argument('--scale', action='store_true')
    args = parser.parse_args()
    ephemeris = Ephemeris(args.kernel)
    output = subprocess.check_output([str(args.probe), str(args.kernel), '--positions'], text=True)
    errors = [[] for _ in range(7)]
    failures = []
    for line in output.splitlines():
        row = json.loads(line)
        index, mode = row['index'], row['mode']
        instant = Instant(JulianDate(row['day_number'], row['hour']), ConstantDeltaT(64))
        definition = Ayanamsa('lahiri', 2451545.0, 23.0, index % 2 == 1)
        options = dict(origin='heliocentric' if mode == 7 and row['body'] not in ('mean_node', 'true_node') else 'geocentric',
                       frame='equatorial' if mode == 5 else 'ecliptic', equinox='mean_of_date' if mode == 6 else 'true_of_date',
                       light_time=mode != 1, solar_deflection=mode != 2, aberration=mode != 3, precession_nutation=mode != 4)
        value = ephemeris.position(row['body'], instant, zodiac=Sidereal(definition,
            'mean_equinox' if index % 2 == 0 else 'apparent') if index % 3 == 0 else None, **options)
        for field, (actual, expected) in enumerate(zip(astuple(value)+(definition.degrees(instant),), row['position']+[row['ayanamsa']])):
            if not math.isfinite(actual) or not math.isfinite(expected):
                raise ValueError('non-finite language comparison')
            error = abs(actual-expected)/max(abs(actual), abs(expected), 1e-300)
            errors[field].append(error)
            if error > 1e-12:
                failures.append((row['body'], index, mode, field, error))
    # Exercise both batch entry points on the same cases as the scalar probe.
    for index in range(12):
        instant = Instant(JulianDate(2451545 + index*401, 12.123456789), ConstantDeltaT(64))
        bodies = ['sun', 'moon', 'mercury', 'venus', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto', 'mean_node', 'true_node']
        assert ephemeris.positions(bodies, instant) == [ephemeris.position(body, instant) for body in bodies]
    lines = ['# M2 language parity and performance', '',
             'Synthetic explicit anchor 23° at J2000 tests parameter propagation; it is',
             'not a historical Lahiri definition or a scientific reference key.', '',
             '| Field | Count | Maximum relative error | P99 | Failures > 1e-12 |',
             '| --- | ---: | ---: | ---: | ---: |']
    for name, values in zip(('longitude', 'latitude', 'distance', 'longitude speed', 'latitude speed', 'distance speed', 'ayanamsa'), errors):
        values.sort()
        lines.append(f'| {name} | {len(values)} | {max(values):.17g} | {values[math.ceil(len(values)*.99)-1]:.17g} | {sum(value > 1e-12 for value in values)} |')
    anchor_path = ROOT / 'tests/vectors/m2-ayanamsa-reference.jsonl'
    anchor_rows = load_vectors([anchor_path])
    anchor_output = subprocess.check_output([str(args.probe), str(args.kernel), '--ayanamsa-vectors', str(anchor_path)], text=True)
    anchor_results = [json.loads(line) for line in anchor_output.splitlines()]
    if len(anchor_results) != len(anchor_rows):
        raise ValueError('anchor language comparison row count differs')
    anchor_errors = []
    for row, result in zip(anchor_rows, anchor_results):
        if row['id'] != result['id'] or len(result['values']) != 2:
            raise ValueError('anchor language comparison identity differs')
        for nutation, expected in zip((False, True), result['values']):
            definition = Ayanamsa(row['input']['name'], include_nutation=nutation, anchor_mode='reference_j2000')
            actual = definition.degrees(vector_instant(row))
            if not math.isfinite(actual) or not math.isfinite(expected):
                raise ValueError('non-finite anchor language comparison')
            error = abs(actual-expected)/max(abs(actual), abs(expected), 1e-300)
            anchor_errors.append(error)
            if error > 1e-12:
                failures.append((row['id'], nutation, error))
    lines += ['', f'Compatibility anchors: {len(anchor_errors)} cross-language values (230 supplied epochs,',
              f'with and without nutation); maximum relative error {max(anchor_errors):.17g}.',
              'Provenance: fitted to a reference implementation at J2000, not published.']
    timings = json.loads(subprocess.check_output([str(args.probe), str(args.kernel), '--apparent-benchmark'], text=True))
    lines += ['', f'Swift optimized, single-threaded, 10,000 calls per mode; architecture {platform.machine()}.',
              'Default measurements include construction of Instant, all apparent steps,',
              'both central speed samples and all six public result fields. Batch calls share immutable contexts; no global cache.', '',
              '| Mode | Calls/s | Seconds |', '| --- | ---: | ---: |']
    by_mode = {row['mode']: row for row in timings}
    for scalar, batch in (('scalar_same_instant', 'batch_same_instant'), ('scalar_series', 'batch_series')):
        if by_mode[scalar]['checksum'] != by_mode[batch]['checksum']:
            raise ValueError(f'{batch} checksum differs from scalar')
    for timing in timings:
        lines.append(f"| {timing['mode']} | {timing['positions_per_second']:,.0f} | {timing['seconds']:.6f} |")
    lines += ['', '`default_moon` evaluates the Moon; `default_mix` cycles through all ten material bodies.',
              '`no_frame` bypasses the entire bias-precession-nutation stage;',
              '`geometric` also disables light time, deflection and aberration.',
              'These controlled bypasses localize cost; they are not alternate accuracy benchmarks.',
              'The 100,000 apparent positions/s target applies to the full default pipeline.',
              '`scalar_same_instant` and `batch_same_instant` evaluate ten bodies at each of 1,000 instants.',
              '`scalar_series` and `batch_series` evaluate the Moon at 10,000 distinct instants.',
              'All four include Instant construction and full rates; paired checksums must match exactly.',
              'The many-body batch computes three output matrices and three observer states per instant',
              'instead of thirty of each. Unique series instants require fresh contexts.']
    if args.scale:
        base = load_vectors([ROOT / 'tests/vectors/positions-horizons.jsonl'])
        with tempfile.TemporaryDirectory(prefix='nirayana-scale-') as directory:
            path = Path(directory)/'vectors.jsonl'
            with path.open('w') as stream:
                for index in range(50_000):
                    row = {key: value for key, value in base[index % len(base)].items() if key != 'source'}
                    row['id'] = f'scale-{index}'
                    stream.write(json.dumps(row)+'\n')
            start = time.perf_counter()
            result = subprocess.run([sys.executable, str(ROOT/'tools/validate_vectors.py'),
                '--vectors', str(path), '--kernel', str(args.kernel), '--report', str(Path(directory)/'report.md')],
                check=True, capture_output=True, text=True)
            elapsed = time.perf_counter()-start
            if '| 50000 |' not in result.stdout:
                raise ValueError('large-run report count missing')
        lines += ['', 'Python CLI single run: 50,000 JSONL rows / 300,000 measurements,',
                  f'including input parsing and report output, in {elapsed:.3f} s ({50_000/elapsed:,.0f} rows/s).',
                  'This repeats recorded independent keys to test runner scale; it does not',
                  'claim 50,000 distinct independent astronomical epochs.']
    if failures:
        lines += ['', 'First language failures:', str(failures[:12])]
    args.report.write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
