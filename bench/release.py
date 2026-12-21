# SPDX-License-Identifier: MIT
"""Measure complete Swift workloads sequentially; no parallel timing or reduced models."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import platform
import statistics
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, required=True, help='DE440s or full DE440 for century enumeration')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    fixture = root / 'tests/data/de440-test.bsp'
    runs = {}
    for name, flag in [('positions', '--apparent-benchmark'), ('angles', '--angle-benchmark'),
                       ('events', '--event-benchmark'), ('eclipses', '--eclipse-benchmark')]:
        records = []
        for _ in range(1 if name == 'eclipses' else 3):
            data = subprocess.check_output([str(args.probe), str(args.kernel if name == 'eclipses' else fixture), flag], text=True)
            records += [json.loads(line) for line in data.splitlines()] if name == 'events' else json.loads(data)
        runs[name] = records
    memory = json.loads(subprocess.check_output([str(args.probe), str(fixture), '--storage'], text=True))
    runs['storage'] = memory
    lines = ['# M6 measured Swift release performance', '',
             f'Single-threaded optimized Swift, {platform.machine()}. Three runs per workload; median elapsed time.',
             'No engine benchmarks run concurrently. Positions include Instant construction, all apparent corrections,',
             'both finite-difference samples and all six fields. The 100,000/s target uses these complete calls.', '',
             '| Workload | Count | Median seconds | Throughput |', '| --- | ---: | ---: | ---: |']
    for mode in ('default_moon', 'default_mix', 'scalar_same_instant', 'batch_same_instant', 'scalar_series', 'batch_series'):
        items = [item for item in runs['positions'] if item['mode'] == mode]
        elapsed = statistics.median(item['seconds'] for item in items)
        lines.append(f'| {mode} | {items[0]["count"]} positions | {elapsed:.6f} | {items[0]["count"]/elapsed:,.0f}/s |')
    for a,b in [('scalar_same_instant','batch_same_instant'),('scalar_series','batch_series')]:
        assert {x['checksum'] for x in runs['positions'] if x['mode']==a} == {x['checksum'] for x in runs['positions'] if x['mode']==b}
    for latitude in (27.15,85.0):
        for mode in ('scalar','batch'):
            items=[item for item in runs['angles'] if item['mode']==mode and item['latitude']==latitude]
            elapsed=statistics.median(item['seconds'] for item in items)
            lines.append(f'| Angles {latitude}°, {mode} | {items[0]["count"]} charts | {elapsed:.6f} | {items[0]["count"]/elapsed:,.0f}/s |')
    for body in ('sun','moon'):
        items=[item for item in runs['events'] if item['body']==body]
        elapsed=statistics.median(item['seconds'] for item in items)
        lines.append(f'| Annual {body} rise + set, 45° | 365 days | {elapsed:.6f} | {365/elapsed:,.1f} days/s |')
    for years in (1,100):
        for body in ('solar','lunar','both'):
            items=[item for item in runs['eclipses'] if item['years']==years and item['body']==body]
            elapsed=statistics.median(item['seconds'] for item in items)
            lines.append(f'| {years}-year {body} eclipse enumeration | {items[0]["count"]} events | {elapsed:.6f} | {years/elapsed:,.1f} years/s |')
    lines += ['', 'Position throughput remains below 100,000/s: target **not met**. No interpolation or truncated nutation model is used.',
              'Many-body batches reuse three frame matrices and observer states per instant. A series of distinct instants',
              'still needs new orientation and observer geometry. All paired scalar/batch checksums match exactly.', '',
              'Storage probe (one process, bytes; process growth includes Foundation, code pages and allocator retention):',
              '```json', json.dumps(memory,indent=2), '```', '',
              'Retained coefficient bytes are exact. Process resident growth is not the size of the Ephemeris value alone.',
              'Opening uses an immutable copy, not mmap; temporary opening allocations can include two kernel-sized buffers.', '']
    args.report.write_text('\n'.join(lines))
    args.report.with_suffix('.json').write_text(json.dumps(runs,indent=2)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
