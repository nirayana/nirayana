# SPDX-License-Identifier: MIT
"""Verify and extract NASA eclipse catalogues; compare complete TT enumerations."""
from pathlib import Path
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import html
import json
import math
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
from nirayana import CalendarDate, ConstantDeltaT, Ephemeris, Instant
from nirayana.eclipses import tt_seconds


def catalogue():
    folder=ROOT/'tests/data/canon'
    result=[]
    months='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    for source in json.loads((folder/'sources.json').read_text()):
        data=(folder/source['file']).read_bytes()
        if sha256(data).hexdigest() != source['sha256']: raise ValueError('NASA source hash mismatch')
        if source['kind']=='conventions': continue
        plain=html.unescape(re.sub('<[^>]+>','',data.decode('utf-8')))
        count=0
        for line in plain.splitlines():
            fields=line.split()
            if len(fields)<12 or not fields[0].isdigit() or fields[2] not in months: continue
            number,year,month,day,clock=fields[:5]
            if not re.fullmatch(r'\d\d:\d\d:\d\d',clock): continue
            h,m,s=map(int,clock.split(':'))
            date=CalendarDate(int(year),months.index(month)+1,int(day),h+m/60+s/3600).to_julian_date()
            kind={'P':'partial','N':'penumbral','T':'total','A':'annular','H':'hybrid'}[fields[8][0]]
            result.append(dict(id=f"nasa-{source['kind']}-{number}",body=source['kind'],kind=kind,
                               tt_jd=date.value,day_number=date.day_number,hour=date.hour,
                               source=source['url'],source_sha256=source['sha256']))
            count+=1
        if count < 200: raise ValueError(f'Unexpected NASA table count {count}')
    return sorted(result,key=lambda row:row['tt_jd'])



def vector_rows():
    """Annual range keys from the preserved tables, covering every DE440s entry."""
    rows=[]
    from nirayana import JulianDate
    entries=catalogue()
    boundaries=[2396752.5+1001/86400]+[CalendarDate(y,1,1).to_julian_date().value for y in range(1850,2151)]+[2506352.5-1001/86400]
    for index,(start,end) in enumerate(zip(boundaries,boundaries[1:])):
        for body in ('solar','lunar'):
            keys=[r for r in entries if r['body']==body and start < r['tt_jd'] <= end]
            rows.append(dict(id=f'nasa-{body}-range-{index:03d}',fn=body+'_eclipse',validation_set='truth',
                input={'after_ut_jd':start,'end_ut_jd':end},
                expect={'count':len(keys),'events':[{'kind':r['kind'],'tt_jd':{'day_number':r['day_number'],'hour':r['hour']}} for r in keys]},
                conventions={'delta_t_model':{'kind':'constant','seconds':0}},
                source={'authority':'Espenak and Meeus NASA Five Millennium Canons','time_scale':'TT',
                        'entries':[{'id':r['id'],'url':r['source'],'sha256':r['source_sha256']} for r in keys]}))
    return rows

def compare(kernel, start_year=1850,end_year=2150,full_coverage=False):
    start=Instant.from_calendar(start_year,1,1,delta_t=ConstantDeltaT(0))
    end=Instant.from_calendar(end_year,1,1,delta_t=ConstantDeltaT(0))
    if full_coverage:
        from nirayana.eclipses import tt_date
        support=Ephemeris(kernel).coverage.intervals
        if len(support)!=1: raise ValueError("full catalogue run requires continuous coverage")
        a,b=support[0]
        if a < (CalendarDate(1801,1,1).to_julian_date().value-2451545)*86400 or b > (CalendarDate(2201,1,1).to_julian_date().value-2451545)*86400:
            raise ValueError("preserved century tables cover 1801..2200; use DE440s for full-coverage validation")
        start=Instant.from_tt(tt_date(a+1001),ConstantDeltaT(0))
        end=Instant.from_tt(tt_date(b-1001),ConstantDeltaT(0))
        margin=[r for r in catalogue() if a < (r["tt_jd"]-2451545)*86400 <= b and not start.tt.value < r["tt_jd"] <= end.tt.value]
        if margin: raise ValueError("catalogue event falls in unsupported endpoint margin")
    expected=[r for r in catalogue() if start.tt.value < r['tt_jd'] <= end.tt.value]
    actual=Ephemeris(kernel).eclipses(start,end,delta_t=ConstantDeltaT(0))
    groups=defaultdict(list); problems=[]
    for body in ('solar','lunar'):
        a=[r for r in actual if r.body==body]; e=[r for r in expected if r['body']==body]
        print(body,'computed',len(a),'canon',len(e),flush=True)
        # Match by date, not zipped offsets: one missing row must not mask later rows.
        used=set()
        for row in e:
            closest=min(range(len(a)),key=lambda i:abs(a[i].time.tt.value-row['tt_jd'])) if a else None
            if closest is None or abs(a[closest].time.tt.value-row['tt_jd']) > 2:
                problems.append({'id':row['id'],'problem':'missing','tt_jd':row['tt_jd']}); continue
            if closest in used: raise ValueError('duplicate match')
            used.add(closest); value=a[closest]
            from nirayana import JulianDate
            error=abs(tt_seconds(value.time.tt)-tt_seconds(JulianDate(row['day_number'],row['hour'])))
            groups[(body,row['kind'])].append((error,value.kind==row['kind']))
            if value.kind!=row['kind'] or error > 60:
                problems.append(dict(id=row['id'],tt_jd=row['tt_jd'],expected=row['kind'],actual=value.kind,seconds=error))
        for i,row in enumerate(a):
            if i not in used: problems.append(dict(problem='extra',body=body,kind=row.kind,tt_jd=row.time.tt.value))
    return expected,actual,groups,problems


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path)
    parser.add_argument('--start-year',type=int,default=1850)
    parser.add_argument('--end-year',type=int,default=2150)
    parser.add_argument('--report',type=Path)
    parser.add_argument('--extract',type=Path)
    parser.add_argument('--full-coverage',action='store_true')
    parser.add_argument('--vectors',type=Path)
    args=parser.parse_args()
    if args.extract:
        args.extract.write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in catalogue()))
    if args.vectors: args.vectors.write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in vector_rows()))
    if not args.kernel: return
    expected,actual,groups,problems=compare(args.kernel,args.start_year,args.end_year,args.full_coverage)
    lines=['# M5 NASA canon enumeration','',('Complete DE440s native range, minus 1001-second numerical endpoint margins; the canon has no events in those margins. TT comparisons.' if args.full_coverage else f'Interval ({args.start_year}-01-01, {args.end_year}-01-01], TT; DE440 shadow geometry.'),'',
           '| Kind | Type | Count | Maximum TT error (s) | P99 (s) | Type failures | Time failures (>60 s) |',
           '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for (body,kind),values in sorted(groups.items()):
        errors=sorted(v[0] for v in values)
        lines.append(f'| {body} | {kind} | {len(values)} | {max(errors):.6f} | {errors[math.ceil(.99*len(errors))-1]:.6f} | {sum(not v[1] for v in values)} | {sum(v>60 for v in errors)} |')
    lines.extend(['',f'Canon counts: {dict(Counter(r["body"] for r in expected))}.',f'Computed counts: {dict(Counter(r.body for r in actual))}.','', 'Disagreements:', '',json.dumps(problems,indent=2)])
    report='\n'.join(lines)+'\n'
    print(report)
    if args.report: args.report.write_text(report)
    if problems: raise SystemExit(1)


if __name__=='__main__': main()
