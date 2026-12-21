# SPDX-License-Identifier: MIT
"""Record official USNO minute-resolution horizon data and diagnose model agreement."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
from nirayana import Ephemeris, Instant, Observer, EventOptions


def fetch(destination):
    cities = [('Singapore',1.35,103.82),('Greenwich',51.48,0),('New York',40.71,-74.01),
              ('Sydney',-33.87,151.21),('Tromso',69.65,18.96),('Ushuaia',-54.8,-68.3)]
    records = []
    for city,latitude,longitude in cities:
        for day in ['2025-03-20','2025-06-21','2025-12-21']:
            query = {'date':day,'coords':f'{latitude},{longitude}','tz':0}
            url = 'https://aa.usno.navy.mil/api/rstt/oneday?'+urlencode(query)
            raw = urlopen(url,timeout=60).read()
            response = json.loads(raw)
            if response.get('error'): raise ValueError(response)
            records.append({'city':city,'date':day,'latitude':latitude,'longitude':longitude,
                            'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'raw_response':raw.decode()})
            print(city,day,flush=True)
    destination.write_text(json.dumps(records,indent=2)+'\n')


def check(path,kernel):
    eph = Ephemeris(kernel)
    output=[]
    for record in json.loads(path.read_text()):
        raw=record['raw_response'].encode()
        assert hashlib.sha256(raw).hexdigest() == record['sha256']
        data=json.loads(raw)['properties']['data']
        day=date.fromisoformat(record['date']); start=Instant.from_calendar(day.year,day.month,day.day)
        observer=Observer(record['latitude'],record['longitude'])
        for body in ('sun','moon'):
            options=EventOptions(refraction='constant')
            for entry in data[body+'data']:
                kind={'Rise':'rise','Set':'set'}.get(entry['phen'])
                if not kind: continue
                value=getattr(eph,'next_'+kind)(body,start,observer,options=options)
                hour,minute=map(int,entry['time'].split(':'))
                residual=None if value.time is None else (value.time.ut.day_number-start.ut.day_number)*86400+value.time.ut.hour*3600-hour*3600-minute*60
                output.append({'city':record['city'],'date':record['date'],'body':body,'fn':kind,
                               'latitude':observer.latitude,'status':value.status,'error_seconds':residual})
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--records',type=Path,default=ROOT/'tests/references/usno-m4.json')
    parser.add_argument('--kernel',type=Path,default=ROOT/'tests/data/de440-test.bsp')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.fetch: fetch(args.records)
    else:
        result=json.dumps(check(args.records,args.kernel),indent=2)+'\n'
        if args.output: args.output.write_text(result)
        else: print(result)
