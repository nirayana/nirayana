# SPDX-License-Identifier: MIT
"""Derive event keys from recorded JPL topocentric airless altitudes, not local output."""
import argparse
from dataclasses import asdict
from datetime import datetime,timezone
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import sys
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
from nirayana import Ephemeris, Instant, JulianDate, ConstantDeltaT, Observer, EventOptions
from nirayana.events import horizon_threshold, bisect
SOURCE=ROOT/'tests/references/horizons-events.json'


def fetch(kernel):
    eph=Ephemeris(kernel); records=[]
    for latitude,height in [(0,0),(45,0),(60,0),(-60,0),(80,0),(-80,0),(45,2000)]:
        for body,identifier in [('sun',10),('moon',301)]:
            observer=Observer(latitude,0,height); requests=[]; dates=[]
            for month in [3,6,12]:
                start=Instant.from_calendar(2025,month,21,delta_t=ConstantDeltaT(69.14))
                for mode,options in [('center',EventOptions(disc='center',refraction='none')),
                    ('upper',EventOptions(refraction='constant')),
                    ('bennett',EventOptions(pressure_hpa=900,temperature_c=0,horizon_degrees=1,horizon_dip=height>0))]:
                    for kind in ['rise','set']:
                        value=getattr(eph,'next_'+kind)(body,start,observer,options=options)
                        if value.time is None: continue
                        # Local output selects a bracket only; every expected root uses JPL observations.
                        seed=value.time.ut
                        epochs=[f'{seed.adding_seconds(offset).value:.12f}' for offset in [-120,-60,0,60,120]]
                        dates.extend(epochs)
                        requests.append({'month':month,'kind':kind,'mode':mode,'epochs':epochs,
                                         'options':asdict(options),'after_ut_jd':start.ut.value})
            for offset in range(0,len(requests),6):
                group=requests[offset:offset+6]
                dates=[epoch for request in group for epoch in request['epochs']]
                parameters={'format':'json','COMMAND':str(identifier),'CENTER':'coord@399','COORD_TYPE':'GEODETIC',
                    'SITE_COORD':f'0,{latitude},{height/1000}','MAKE_EPHEM':'YES','EPHEM_TYPE':'OBSERVER',
                    'TLIST':' '.join(dates),'QUANTITIES':'4,20,30,49','CSV_FORMAT':'YES','ANG_FORMAT':'DEG',
                    'EXTRA_PREC':'YES','CAL_FORMAT':'JD','REF_SYSTEM':'ICRF','APPARENT':'AIRLESS'}
                url='https://ssd.jpl.nasa.gov/api/horizons.api?'+urllib.parse.urlencode({k:v if k=='format' else "'"+v+"'" for k,v in parameters.items()})
                response=json.load(urllib.request.urlopen(url,timeout=60))
                if 'error' in response or '$$SOE' not in response.get('result',''): raise ValueError(response)
                records.append({'body':body,'observer':asdict(observer),'requests':group,'parameters':parameters,'url':url,
                    'retrieved_utc':datetime.now(timezone.utc).isoformat(),'sha256':hashlib.sha256(response['result'].encode()).hexdigest(),
                    'response':response})
                SOURCE.write_text(json.dumps(records,indent=2)+'\n')
                print(body,latitude,height,offset,len(group),flush=True)



def interpolation(xs,ys,x):
    total=0.0
    for i,y in enumerate(ys):
        factor=1.0
        for j,other in enumerate(xs):
            if i!=j: factor *= (x-other)/(xs[i]-other)
        total += y*factor
    return total


def extract():
    rows=[]; maximum=0.0
    for record in json.loads(SOURCE.read_text()):
        text=record['response']['result']
        if hashlib.sha256(text.encode()).hexdigest()!=record['sha256']: raise ValueError('JPL record hash mismatch')
        if 'DE441' not in text or 'Elevation_(a-app)' not in text: raise ValueError('unexpected JPL model or frame')
        lines=text.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()
        # Horizons sorts TLIST. Pair printed JD to the exact requested epoch by nearest time.
        available={Decimal(epoch):None for epoch in record['parameters']['TLIST'].split()}
        for line in lines:
            fields=[x.strip() for x in line.split(',')]
            key=min(available,key=lambda t:abs(t-Decimal(fields[0])))
            if available[key] is not None: raise ValueError('duplicate JPL epoch')
            available[key]=(fields,line)
        observer=Observer(**record['observer'])
        for request in record['requests']:
            options=EventOptions(**request['options']); xs=[]; ys=[]; deltas=[]; original=[]
            base=Decimal(request['epochs'][2]); base_jd=JulianDate.from_value(float(base))
            for raw in request['epochs']:
                fields,line=available[Decimal(raw)]; original.append(line)
                # CSV: JD, visibility flags (2), azimuth, elevation, distance, range-rate, TDB-UT, DUT1.
                dut=float(fields[8]); x=float((Decimal(raw)-base)*86400)+dut
                instant=Instant(base_jd.adding_seconds(x),ConstantDeltaT(float(fields[7])-dut))
                delta=float(fields[7])-dut-instant.tdb_minus_tt_seconds
                radius=options.sun_radius_km if record['body']=='sun' else options.moon_radius_km
                limb=math.degrees(math.asin(radius/(float(fields[5])*149597870.7))) if options.disc=='upper_limb' else 0
                xs.append(x); ys.append(float(fields[4])+limb-horizon_threshold(observer,options)); deltas.append(delta)
            if ys[0]*ys[-1]>=0: raise ValueError('JPL samples do not bracket crossing')
            root=bisect(lambda x:interpolation(xs,ys,x),xs[0],xs[-1],1e-7)
            inner=bisect(lambda x:interpolation(xs[1:4],ys[1:4],x),xs[1],xs[3],1e-7)
            disagreement=abs(root-inner); maximum=max(maximum,disagreement)
            if disagreement>0.001: raise ValueError('event interpolation is insufficiently converged')
            if (ys[-1]>ys[0]) != (request['kind']=='rise'): raise ValueError('wrong crossing direction')
            ut=base_jd.adding_seconds(root)
            delta=interpolation(xs,deltas,root)
            conventions=dict(request['options'],delta_t_model={'kind':'constant','seconds':delta})
            rows.append({'id':f"jpl-event-{record['body']}-{observer.latitude}-{observer.elevation_m}-{request['month']}-{request['mode']}-{request['kind']}",
                'fn':request['kind'],'validation_set':'truth','input':{'body':record['body'],'after_ut_jd':request['after_ut_jd'],
                    **record['observer'],'window_days':1},'expect':{'status':'event','ut_jd':{'day_number':ut.day_number,'hour':ut.hour}},
                'conventions':conventions,'source':{'record':'tests/references/horizons-events.json','sha256':record['sha256'],
                    'lines':original,'epochs_utc_jd':request['epochs'],'interpolation_agreement_seconds':disagreement,
                    'derivation':'JPL DE441 airless topocentric altitude and range; explicit published limb/refraction target; five-point root checked against three points; UT1=UTC+DUT1'}})
    destination=ROOT/'tests/vectors/events-horizons.jsonl'
    destination.write_text(''.join(json.dumps(row,separators=(',',':'))+'\n' for row in rows))
    print('Derived',len(rows),'keys; maximum interpolation difference',maximum,'seconds')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--kernel',type=Path,default=ROOT/'tests/data/de440-test.bsp'); args=parser.parse_args()
    if args.fetch: fetch(args.kernel)
    extract()
