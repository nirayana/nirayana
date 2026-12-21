# SPDX-License-Identifier: MIT
"""Event language parity and single-thread 365-day Swift batch measurement."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'));sys.path.insert(0,str(ROOT/'tools'))
from nirayana import Ephemeris, Instant, EventOptions
from validate_vectors import event_configuration,load_vectors


def parity(probe,kernel):
    rows=load_vectors([ROOT/'tests/vectors/events-horizons.jsonl'])
    # Additional structural parity cases; these are not independent accuracy keys.
    for body in ['sun','moon']:
        for latitude in [0,45,80,-80,90,-90]:
            for month,day in [(3,1),(6,21),(12,21)]:
                for kind in ['rise','set']:
                    for mode in [0,1]:
                        row={'id':f'parity-{body}-{latitude}-{month}-{kind}-{mode}','fn':kind,
                            'input':{'body':body,'after_ut_jd':Instant.from_calendar(2026,month,day).ut.value,
                                'latitude':latitude,'longitude':400,'elevation_m':2000,'window_days':1},
                            'conventions':dict(asdict(EventOptions(pressure_model='standard_atmosphere' if mode else 'fixed',
                                pressure_hpa=0 if mode==0 else 1010,temperature_c=0,horizon_dip=bool(mode))),
                                delta_t_model={'kind':'constant','seconds':64})}
                        rows.append(row)
    eph=Ephemeris(kernel)
    from m4_reference import supplied_rows,in_coverage
    rows.extend(in_coverage(supplied_rows(),kernel))
    with tempfile.TemporaryDirectory(prefix='nirayana-events-') as temporary:
        path=Path(temporary)/'rows.jsonl';path.write_text(''.join(json.dumps(row)+'\n' for row in rows))
        process=subprocess.run([str(probe),str(kernel),'--events',str(path)],text=True,capture_output=True,check=True)
    actual=[json.loads(line) for line in process.stdout.splitlines()]
    if len(actual)!=len(rows): raise ValueError('missing Swift parity rows')
    maximum=0.; count=0; statuses={}
    for row,value in zip(rows,actual):
        if row['fn']=='position':
            from validate_vectors import vector_instant
            position=eph.position(row['input']['body'],vector_instant(row),zodiac=row['input']['zodiac'])
            if value['id']!=row['id'] or value['status']!='position': raise ValueError('position parity row mismatch')
            for a,b in zip([position.longitude,position.latitude],value['values']):
                relative=abs(a-b)/max(abs(a),abs(b)) if a or b else 0
                maximum=max(maximum,relative);count+=1
                if relative>1e-12: raise ValueError('position parity failed: '+row['id'])
            continue
        after,observer,options,model=event_configuration(row)
        result=getattr(eph,'next_'+row['fn'])(row['input']['body'],after,observer,
            window_days=row['input']['window_days'],options=options,delta_t=model)
        if value['id']!=row['id'] or value['status']!=result.status or value.get('reason')!=result.reason:
            raise ValueError('Swift/Python status mismatch: '+row['id'])
        statuses[result.status]=statuses.get(result.status,0)+1
        python=list(eph.event_altitude(row['input']['body'],after,observer,options)); swift=value['values']
        if result.time is not None: python.append(result.time.ut.value);swift.append(value['ut_jd'])
        for a,b in zip(python,swift):
            relative=abs(a-b)/max(abs(a),abs(b)) if a or b else 0
            maximum=max(maximum,relative);count+=1
            if relative>1e-12: raise ValueError(f'language mismatch {row["id"]}: {a}, {b}, {relative}')
    return len(rows),count,maximum,statuses


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe',type=Path,required=True)
    parser.add_argument('--kernel',type=Path,default=ROOT/'tests/data/de440-test.bsp')
    parser.add_argument('--report',type=Path,default=ROOT/'docs/M4-PARITY.md')
    parser.add_argument('--benchmark',action='store_true');args=parser.parse_args()
    rows,count,maximum,statuses=parity(args.probe,args.kernel)
    report=f'# M4 language parity\n\n{rows} rows; {count} numeric values; maximum relative difference {maximum:.12g}; zero failures at 1e-12.\n\nStatuses: {statuses}.\n'
    if args.benchmark:
        process=subprocess.run([str(args.probe),str(args.kernel),'--event-benchmark'],text=True,capture_output=True,check=True)
        report+='\nSingle-thread Swift release build, 365 consecutive UT1 days, latitude 45°, longitude 0°, default published ΔT and event options. Kernel already opened; timing includes time conversion and both events.\n\n| Body | Days | Events | Seconds | Days/s |\n| --- | ---: | ---: | ---: | ---: |\n'
        for line in process.stdout.splitlines():
            x=json.loads(line); report+=f'| {x["body"]} | {x["days"]} | {x["events"]} | {x["seconds"]:.6f} | {x["days_per_second"]:.3f} |\n'
    args.report.write_text(report);print(report)

if __name__=='__main__': main()
