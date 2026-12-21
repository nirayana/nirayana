# SPDX-License-Identifier: MIT
"""Measure M3 language parity and single-threaded Swift birth-time windows."""
import argparse
import json
import math
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'python'))
from nirayana import Ayanamsa, ConstantDeltaT, Instant, JulianDate, Sidereal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'tests/data/de440-test.bsp')
    parser.add_argument('--report', type=Path, default=ROOT/'docs/VALIDATION-M3-PARITY.md')
    args = parser.parse_args()
    output = subprocess.check_output([str(args.probe), str(args.kernel), '--angles'], text=True)
    errors = [[] for _ in range(6)]
    names = ('lahiri', 'krishnamurti', 'raman', 'fagan_bradley', 'yukteshwar')
    for line in output.splitlines():
        row = json.loads(line)
        instant = Instant(JulianDate(row['day_number'], row['hour']), ConstantDeltaT(row['delta_t']))
        zodiac = None if row['mode'] == 0 else Sidereal(Ayanamsa(names[(row['mode']-1)%5],
            include_nutation=row['nutation'], anchor_mode='reference_j2000'),
            convention='apparent' if row['mode'] > 5 else 'mean_equinox')
        value = instant.angles(latitude=row['latitude'], longitude=row['longitude'], zodiac=zodiac)
        values = (value.ascendant, value.mc, value.armc,
            instant.sidereal_time(kind='mean', longitude=row['longitude']),
            instant.sidereal_time(kind='apparent', longitude=row['longitude']), *value.whole_sign_cusps)
        if len(row['values']) != len(values):
            raise ValueError('language comparison shape differs')
        for index, (actual, expected) in enumerate(zip(values, row['values'])):
            if not math.isfinite(actual) or not math.isfinite(expected):
                raise ValueError('nonfinite language comparison')
            errors[min(index, 5)].append(abs(actual-expected)/max(abs(actual), abs(expected), 1e-300))
    if len(errors[0]) != 5808:
        raise ValueError('language comparison row count differs')
    lines = ['# M3 language parity and performance', '',
        '5,808 cases: 1850, 2000 and 2145; both equinoxes and solstices; four daily',
        'hours; eleven latitudes through ±89°; tropical and all five fitted ayanamsas,',
        'both sidereal conventions, with/without ayanamsa nutation; constant ΔT 0, −1, 64 and 6,400 seconds.',
        'These are language comparisons, not independent scientific keys.', '',
        '| Field | Count | Maximum relative error | P99 | Failures > 1e-12 |',
        '| --- | ---: | ---: | ---: | ---: |']
    failures = 0
    for name, values in zip(('Ascendant', 'MC', 'ARMC', 'GMST', 'GAST', 'cusps'), errors):
        values.sort()
        count = sum(value > 1e-12 for value in values)
        failures += count
        lines.append(f'| {name} | {len(values)} | {max(values):.17g} | {values[math.ceil(.99*len(values))-1]:.17g} | {count} |')
    timings = json.loads(subprocess.check_output([str(args.probe), str(args.kernel), '--angle-benchmark'], text=True))
    for latitude in (27.15, 85):
        pair = [row for row in timings if row['latitude'] == latitude]
        if len(pair) != 2 or pair[0]['checksum'] != pair[1]['checksum']:
            raise ValueError('scalar/batch angle checksums differ')
    lines += ['', f'Swift optimized, single-threaded, {platform.machine()}. Each measurement evaluates',
        '500 distinct two-hour windows, 121 one-minute instants per window (60,500 angles).',
        'Includes Instant construction, full IAU 2006/2000A, Ascendant/MC/ARMC, all',
        'twelve cusps and result allocation. Kernel opening is outside the timed region.',
        'Scalar and batch checksums agree exactly. No M3 throughput target is specified.', '',
        '| Latitude | Mode | Angles/s | Seconds |', '| ---: | --- | ---: | ---: |']
    for row in timings:
        lines.append(f"| {row['latitude']} | {row['mode']} | {row['angles_per_second']:,.0f} | {row['seconds']:.6f} |")
    lines += ['', 'The batch validates the location and computes its latitude trigonometry once.',
        'Every distinct instant still requires a full orientation; no time interpolation or',
        'mutable cache is used. M2 position-series optimization remains deferred to M6.']
    args.report.write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
