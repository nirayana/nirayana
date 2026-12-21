# SPDX-License-Identifier: MIT
"""Eclipse enumeration language parity and single-thread Swift timing."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
from nirayana import Ephemeris, Instant, ConstantDeltaT, EclipseOptions


def requests(full=False):
    rows=[]
    windows=[(1990,2030)]
    if full: windows=[(1850,1900),(1900,2000),(2000,2100),(2100,2150)]
    for start,end in windows:
        rows.append(dict(id=f'canon-{start}-{end}',start=Instant.from_calendar(start,1,1,delta_t=ConstantDeltaT(0)).ut.value+(0 if full else 1),
                         end=Instant.from_calendar(end,1,1,delta_t=ConstantDeltaT(0)).ut.value-(0 if full else 1)))
    for year in ([1856,1864,1872,1882,1900,1951,1986,1988,2016,2042] if full else [2000,2016,2023]):
        for shadow in ['danjon','chauvenet']:
            for mode in [0,1]:
                row=dict(id=f'options-{year}-{shadow}-{mode}',start=Instant.from_calendar(year,1,1).ut.value,
                         end=Instant.from_calendar(year+1,1,1).ut.value,shadow_enlargement=shadow,
                         delta_t=64.25,scan_step_days=1.0 if mode else 2.0,
                         earth_flattening=0.0 if mode else 1/298.257223563,
                         moon_longitude_offset_arcsec=.5 if mode else 0,
                         moon_latitude_offset_arcsec=-.25 if mode else 0)
                rows.append(row)
    if full: rows.append(dict(id='coverage-final',start=2506331.5,end=2506352.5-1001/86400))
    return rows


def parity(probe,kernel,full):
    rows=requests(full)
    with tempfile.TemporaryDirectory(prefix='nirayana-eclipses-') as temporary:
        path=Path(temporary)/'rows.jsonl';path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
        output=subprocess.run([str(probe),str(kernel),'--eclipses',str(path)],check=True,capture_output=True,text=True)
    output=[json.loads(line) for line in output.stdout.splitlines()]
    if len(output)!=len(rows): raise ValueError('missing parity windows')
    maximum=0.;count=0;events=0
    eph=Ephemeris(kernel)
    for row,result in zip(rows,output):
        if result['id']!=row['id']: raise ValueError('parity window order')
        model=ConstantDeltaT(row.get('delta_t',0))
        options=EclipseOptions(**{k:v for k,v in row.items() if k in EclipseOptions.__dataclass_fields__})
        values=eph.eclipses(Instant(row['start'],model),Instant(row['end'],model),body=row.get('body'),options=options,delta_t=model)
        if len(values)!=len(result['events']): raise ValueError('parity event count: '+row['id'])
        events+=len(values)
        for value,target in zip(values,result['events']):
            if value.kind!=target['kind'] or value.body!=target['body']: raise ValueError('parity type: '+row['id'])
            for field,number in [('tt_day',value.time.tt.day_number),('tt_hour',value.time.tt.hour),('ut_day',value.time.ut.day_number),('ut_hour',value.time.ut.hour)]:
                actual=target[field];relative=abs(actual-number)/max(abs(actual),abs(number)) if actual or number else 0
                maximum=max(maximum,relative);count+=1
                if relative>1e-12: raise ValueError(f'parity {row["id"]} {field}: {number} vs {actual}, {relative}')
    return len(rows),events,count,maximum


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe',type=Path,required=True)
    parser.add_argument('--kernel',type=Path,default=ROOT/'tests/data/de440-test.bsp')
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--benchmark',action='store_true')
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    windows,events,count,maximum=parity(args.probe,args.kernel,args.full)
    text=f'# M5 Swift/Python parity\n\n{windows} windows; {events} events; {count} numeric comparisons.\n\nMaximum relative error: {maximum:.17g}; bound 1e-12. Counts and types exact.\n'
    if args.benchmark:
        process=subprocess.run([str(args.probe),str(args.kernel),'--eclipse-benchmark'],check=True,capture_output=True,text=True)
        data=json.loads(process.stdout)
        text+='\n| Kind | Years | Count | Median seconds (3 runs) | Minimum | Maximum |\n| --- | ---: | ---: | ---: | ---: | ---: |\n'
        for body in ['solar','lunar','both']:
            for years in [1,100]:
                rows=[r for r in data if r['body']==body and r['years']==years]
                times=[r['seconds'] for r in rows]
                text+=f'| {body} | {years} | {rows[0]["count"]} | {statistics.median(times):.6f} | {min(times):.6f} | {max(times):.6f} |\n'
    args.report.write_text(text);print(text)


if __name__=='__main__': main()
