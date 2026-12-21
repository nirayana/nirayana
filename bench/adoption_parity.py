# SPDX-License-Identifier: MIT
"""Check public M7 Swift/Python results with the committed kernel; not truth keys."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'python'))
from nirayana import Ephemeris, Instant, Observer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe', type=Path, required=True)
    args = parser.parse_args()
    kernel = ROOT / 'tests/data/de440-test.bsp'
    values = json.loads(subprocess.check_output([str(args.probe), str(kernel), '--adoption-values']))
    eph = Ephemeris(kernel)
    series = eph.rise_set_series('sun', Instant.from_calendar(2025, 1, 1), 365, Observer(45, 0))
    roots = [result for day in series for result in (day.rise, day.set)]
    if len(values['roots']) != len(roots) or len(roots) != 730:
        raise ValueError('event count mismatch')
    maximum = 0.0
    for result, (day, hour) in zip(roots, values['roots']):
        if result.status != 'event':
            raise ValueError('ordinary solar event missing')
        maximum = max(maximum, abs((result.time.ut.day_number-day)*86400+(result.time.ut.hour-hour)*3600))
    if maximum > 1e-6:
        raise ValueError(f'event parity exceeds one microsecond: {maximum}')
    if len(values['orientation']) != 3 or any(len(row) != 4 for row in values['orientation']):
        raise ValueError('orientation field count mismatch')
    tilt = 0.0
    for year, row in zip((1800, 2000, 2200), values['orientation']):
        o = Instant.from_calendar(year, 1, 1).earth_orientation()
        for a, b in zip((o.mean_obliquity, o.true_obliquity, o.nutation_longitude, o.nutation_obliquity), row):
            tilt = max(tilt, abs(a-b))
            if abs(a-b) > 1e-12*max(abs(a), abs(b), 1e-15):
                raise ValueError('orientation relative parity exceeds 1e-12')
    print(json.dumps(dict(events=730, maximum_seconds=maximum, orientation_fields=12,
                          maximum_orientation_degrees=tilt), sort_keys=True))


if __name__ == '__main__':
    main()
