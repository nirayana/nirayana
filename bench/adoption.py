# SPDX-License-Identifier: MIT
"""Compare all recorded keys with a pre-change implementation snapshot, not new truth data."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
sys.path.insert(0,str(ROOT/'tools'))
import release_gate as gate
from nirayana import Ephemeris


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path,required=True)
    parser.add_argument('--snapshot',type=Path,required=True)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--report',type=Path)
    parser.add_argument('--title',default='M7 unchanged external-key audit')
    args=parser.parse_args()
    if ROOT == args.snapshot.resolve() or ROOT in args.snapshot.resolve().parents:
        raise ValueError('large implementation snapshots must remain outside the repository')
    actual=[]
    for name in ('next_rise','next_set'):
        original=getattr(Ephemeris,name)
        def recorded(self,*a,_original=original,_name=name,**kw):
            result=_original(self,*a,**kw)
            actual.append(dict(method=_name,status=result.status,reason=result.reason,
                time=None if result.time is None else [result.time.ut.day_number,result.time.ut.hour]))
            return result
        setattr(Ephemeris,name,recorded)
    measurements=[]; failures=0; count=0
    for entry,rows in gate.inventory(ROOT/'tests/vectors',gate.MANIFEST):
        values=gate.evaluate(rows,args.kernel,entry['profile'])
        count+=len(rows);failures+=sum(gate.failed(v) for v in values)
        measurements += [dict(file=entry['name'],function=v.function,unit=v.units,id=v.identifier,error=v.error,
                             tolerance=v.tolerance,informational=v.informational) for v in values]
    result=dict(measurements=measurements,events=actual)
    args.snapshot.write_text(json.dumps(result))
    if args.baseline:
        before=json.loads(args.baseline.read_text())
        if len(before['measurements'])!=len(measurements) or len(before['events'])!=len(actual):
            raise ValueError('before/after count mismatch')
        groups=defaultdict(list); changed=0
        for a,b in zip(before['measurements'],measurements):
            if (a['file'],a['id'],a['unit']) != (b['file'],b['id'],b['unit']):
                raise ValueError('before/after identity mismatch')
            groups[a['function'],a['unit']].append((a['error'],b['error']))
            changed += a['error'] != b['error']
        time_changes=[];status_changes=0
        for a,b in zip(before['events'],actual):
            status_changes += (a['method'],a['status'],a['reason']) != (b['method'],b['status'],b['reason'])
            if a['time'] and b['time']:
                difference=(b['time'][0]-a['time'][0])*86400+(b['time'][1]-a['time'][1])*3600
                if difference:time_changes.append(difference)
        lines=['# '+args.title,'',
               f'{count} rows; {len(measurements)} measured fields; {failures} enforced failures.',
               f'{changed} changed errors; {len(time_changes)} changed split event times; {status_changes} changed statuses/reasons.',
               f'Maximum event-time movement: {max(map(abs,time_changes),default=0):.17g} s.','',
               '| Function | Unit | Fields | Before maximum | After maximum | Changed fields |',
               '| --- | --- | ---: | ---: | ---: | ---: |']
        for (fn,unit),pairs in sorted(groups.items()):
            lines.append(f'| {fn} | {unit} | {len(pairs)} | {max(a for a,b in pairs):.17g} | {max(b for a,b in pairs):.17g} | {sum(a!=b for a,b in pairs)} |')
        lines += ['', 'All original vector bytes and acceptance profiles remain unchanged. Informational reference rates,',
                  'analytic parity and the historical/future ΔT diagnostic remain informational; their errors are',
                  'included in this before/after table, not relabelled accuracy passes. Published scalar event',
                  'searches retain the 1.0 algorithm. Predictive batch movement is measured separately.', '']
        report='\n'.join(lines)
        if args.report:args.report.write_text(report)
        print(report)
        if changed or time_changes or status_changes: raise SystemExit(1)
    if failures:raise SystemExit(1)


if __name__=='__main__':main()
