# SPDX-License-Identifier: MIT
"""Measure each event convention against an explicit baseline at fixed latitudes."""
import argparse
from dataclasses import replace
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
from nirayana import Ephemeris, Instant, Observer, EventOptions, ConstantDeltaT
from nirayana.events import search_events


def difference(a,b):
    if a.time is None or b.time is None: return None
    return (a.time.ut.day_number-b.time.ut.day_number)*86400+(a.time.ut.hour-b.time.ut.hour)*3600


def measure(kernel):
    eph=Ephemeris(kernel); rows=[]; base=EventOptions()
    changes=[('Disc center',replace(base,disc='center'),0,False),
        ('No refraction',replace(base,refraction='none'),0,False),
        ('Constant 34 arcmin refraction',replace(base,refraction='constant'),0,False),
        ('Pressure 900 hPa',replace(base,pressure_hpa=900),0,False),
        ('Temperature 0 C',replace(base,temperature_c=0),0,False),
        ('Temperature 20 C',replace(base,temperature_c=20),0,False),
        ('Horizon +1 degree',replace(base,horizon_degrees=1),0,False),
        ('Elevation 2000 m, no dip',base,2000,False),
        ('Add dip at 2000 m',replace(base,horizon_dip=True),2000,True),
        ('Standard-atmosphere pressure at 2000 m',replace(base,pressure_model='standard_atmosphere'),2000,True),
        ('Scan step 60 seconds',replace(base,scan_step_seconds=60),0,False),
        ('Derivative step 1 second',replace(base,derivative_step_seconds=1),0,False)]
    for body in ['sun','moon']:
        for latitude in [0,45,60]:
            for month in [3,6,12]:
                start=Instant.from_calendar(2026,month,21,delta_t=ConstantDeltaT(69))
                baselines={height:search_events(eph,body,start,Observer(latitude,0,height),options=base) for height in [0,2000]}
                for label,options,height,relative_high in changes:
                    values=search_events(eph,body,start,Observer(latitude,0,height),options=options)
                    for kind,value,target in zip(['rise','set'],values,baselines[2000 if relative_high else 0]):
                        rows.append({'body':body,'latitude':latitude,'month':month,'kind':kind,'option':label,
                            'shift_seconds':difference(value,target),'status':value.status,'baseline_status':target.status})
    return rows


def report(rows):
    lines=['# M4 measured convention effects','','Baseline: 2026 March/June/December 21, longitude 0°, constant ΔT 69 s, upper limb, Bennett, 1010 hPa, 10 °C, zero horizon, sea level, no dip. Each choice changes only the named setting. Dip and standard-atmosphere rows compare against the 2000 m no-dip baseline. Positive March-rise shifts mean later. These are model sensitivities, not accuracy keys.','','| Body | Choice | March rise shift at 0° / 45° / 60° (s) | Largest absolute rise/set shift over three dates at 0° / 45° / 60° (s) |','| --- | --- | --- | --- |']
    for body in ['sun','moon']:
        for choice in dict.fromkeys(row['option'] for row in rows):
            values=[]; maxima=[]
            for latitude in [0,45,60]:
                subset=[r for r in rows if r['body']==body and r['option']==choice and r['latitude']==latitude]
                march=next(r for r in subset if r['month']==3 and r['kind']=='rise')
                values.append('no event' if march['shift_seconds'] is None else f'{march["shift_seconds"]:+.3f}')
                numeric=[abs(r['shift_seconds']) for r in subset if r['shift_seconds'] is not None]
                maxima.append(f'{max(numeric):.3f}' if numeric else 'no event')
            lines.append(f'| {body} | {choice} | '+ ' / '.join(values)+' | '+' / '.join(maxima)+' |')
    missing=[r for r in rows if r['shift_seconds'] is None]
    lines+=['',f'{len(missing)} comparisons have no event; these are omitted from numeric maxima, not treated as zero.']
    for key in sorted({(r['body'],r['latitude'],r['month'],r['kind'],r['option'],r['baseline_status'],r['status']) for r in missing}):
        lines.append('- '+str(key))
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path,default=ROOT/'tests/data/de440-test.bsp')
    parser.add_argument('--report',type=Path,default=ROOT/'docs/M4-CONVENTIONS.md');args=parser.parse_args()
    text=report(measure(args.kernel));args.report.write_text(text);print(text)
