# SPDX-License-Identifier: MIT
"""Audit immutable supplied M4 keys, with optional explicit refraction comparison bounds."""
import argparse
import hashlib
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
from nirayana import Ephemeris,Instant,SPKCoverageError,ConstantDeltaT
from validate_vectors import (load_vectors,evaluate_vectors,markdown_report,failed,
                              finite_number,event_configuration,julian_date)

IDENTITIES={
    'm4-events-reference.jsonl':'21167a9334b9d6787d60b8b42bbef2af515a6579a6008c97313f8b32e01f1507',
    'm4-ayanamsas-reference.jsonl':'f72e8d342191bbbe67cd335229b30a022d1c51922f5c2f2f4d9b4cc4d75b2988',
}


def supplied_rows():
    paths=[ROOT/'tests/vectors'/name for name in IDENTITIES]
    for path in paths:
        if hashlib.sha256(path.read_bytes()).hexdigest()!=IDENTITIES[path.name]:
            raise ValueError('supplied M4 vector hash mismatch: '+path.name)
    return load_vectors(paths,default_validation_set='reference_jpl')


def in_coverage(rows,kernel):
    eph=Ephemeris(kernel); retained=[]
    for row in rows:
        if row['fn'] in ('rise','set'):
            start,_,_,model=event_configuration(row)
            end=Instant(start.ut.adding_seconds(row['input']['window_days']*86400+30),model)
            start=Instant(start.ut.adding_seconds(-30),model)
        else:
            from validate_vectors import vector_instant
            start=vector_instant(row);end=Instant(start.ut.adding_seconds(3600),
                ConstantDeltaT(start.delta_t_seconds))
        try: eph.coverage.require(start,end)
        except SPKCoverageError: continue
        retained.append(row)
    return retained


def comparison_rows(rows,seconds=None,arcsec=None):
    for name,value in [('seconds',seconds),('arcsec',arcsec)]:
        if value is not None: finite_number(value,name,nonnegative=True)
    result=[]
    for row in rows:
        conventions=dict(row['conventions'])
        if row['fn'] in ('rise','set') and conventions.get('refraction','bennett')!='none':
            if seconds is not None: conventions['absolute_tolerance_seconds']=seconds
            if arcsec is not None: conventions['absolute_tolerance_arcsec']=arcsec
        result.append(dict(row,conventions=conventions))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path,required=True)
    parser.add_argument('--refraction-seconds',type=float)
    parser.add_argument('--refraction-arcsec',type=float)
    parser.add_argument('--report',type=Path,required=True);args=parser.parse_args()
    rows=supplied_rows()
    selected=comparison_rows(rows,args.refraction_seconds,args.refraction_arcsec)
    values=evaluate_vectors(selected,args.kernel)
    report=markdown_report(values,'M4 supplied numeric validation')
    if args.refraction_seconds is not None or args.refraction_arcsec is not None:
        report+='\nExplicit comparison profile, applied in memory only to refracted rows: '
        report+=f'{args.refraction_seconds} seconds / {args.refraction_arcsec} arcseconds. '
        report+='Physical options and expected numbers are unchanged; original file hashes remain verified. Default library accuracy bounds remain 2 s / 2 arcsec.\n'
    else:
        report+='\nOriginal supplied conventions, including default 2 s / 2 arcsec bounds. Refraction convention failures are intentionally visible.\n'
    report+='\nThe 348 event rows contain 270 events (172 below 60 degrees, 98 altitude checks), 40 always-above, 36 always-below, and two opposite-event-only results. Tangency retests described by the maintainer are not in this file.\n'
    args.report.write_text(report);print(report)
    if any(failed(x) for x in values): raise SystemExit(1)

if __name__=='__main__': main()
