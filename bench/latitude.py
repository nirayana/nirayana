# SPDX-License-Identifier: MIT
"""Annual latitude regression, conditioning counts and language parity; not truth keys."""
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'python'))
from nirayana import Ephemeris, Instant, Observer
import nirayana.events as events


def compare(first, second):
    if len(first) != len(second):
        raise ValueError('event count mismatch')
    changed = 0
    maximum = 0.0
    for a, b in zip(first, second):
        if (a['status'], a.get('reason')) != (b['status'], b.get('reason')):
            raise ValueError('event status/reason mismatch')
        if a['status'] == 'event':
            if not all(math.isfinite(v) for v in a['ut']+b['ut']):
                raise ValueError('nonfinite event time')
            seconds = (a['ut'][0]-b['ut'][0])*86400+(a['ut'][1]-b['ut'][1])*3600
            changed += seconds != 0
            maximum = max(maximum, abs(seconds))
    if maximum > 1e-6:
        raise ValueError(f'root movement exceeds one microsecond: {maximum}')
    return changed, maximum


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'tests/data/de440-test.bsp')
    parser.add_argument('--before-values', type=Path)
    parser.add_argument('--before-timing', type=Path)
    parser.add_argument('--after-timing', type=Path)
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    rows = json.loads(subprocess.check_output([str(args.probe), str(args.kernel), '--latitude-values']))
    old = {r['site']: r for r in json.loads(args.before_values.read_text())} if args.before_values else None
    ephemeris = Ephemeris(args.kernel)
    original = events.solar_crossings
    counts = []
    def counted(*a, **kw):
        result = original(*a, **kw)
        counts.append(result is not None)
        return result
    events.solar_crossings = counted
    report = []
    for row in rows:
        counts.clear()
        series = ephemeris.rise_set_series('sun', Instant.from_calendar(2025,1,1),365,
                                          Observer(row['latitude'], row['longitude']))
        actual = []
        for day in series:
            for result in (day.rise, day.set):
                value = dict(status=result.status)
                if result.time: value['ut'] = [result.time.ut.day_number,result.time.ut.hour]
                if result.reason: value['reason'] = result.reason
                actual.append(value)
        _, parity = compare(actual, row['events'])
        _, scan = compare(row['events'], row['scan'])
        changed, movement = compare(old[row['site']]['events'], row['events']) if old else (None,None)
        if len(counts) != 365: raise ValueError('conditioning count mismatch')
        report.append(dict(site=row['site'],latitude=row['latitude'],longitude=row['longitude'],
            predicted_days=sum(counts),scan_days=365-sum(counts),changed_times=changed,
            maximum_movement_seconds=movement,maximum_scan_difference_seconds=scan,
            maximum_language_difference_seconds=parity,maximum_clearance_degrees=row['maximum_clearance_degrees'],
            status_changes=0))
    events.solar_crossings = original
    result = dict(audit=report)
    if args.before_timing and args.after_timing:
        before = json.loads(args.before_timing.read_text())
        after = json.loads(args.after_timing.read_text())
        result['timings'] = dict(before=before,after=after)
        result['medians_ms'] = [dict(site=site, before=statistics.median(r['seconds']*1000 for r in before if r['site']==site),
            after=statistics.median(r['seconds']*1000 for r in after if r['site']==site)) for site in dict.fromkeys(r['site'] for r in before)]
    text = json.dumps(result,indent=2)
    if args.json: args.json.write_text(text+'\n')
    print(text)


if __name__ == '__main__':
    main()
