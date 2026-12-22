# SPDX-License-Identifier: MIT
"""NASA enumeration and structural boundary regressions for eclipse geometry."""
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import pytest
from nirayana import (CalendarDate, ConstantDeltaT, EclipseError, EclipseOptions, Ephemeris,
                      Instant, JulianDate, SPKCoverageError, TimeError)

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from canon_eclipses import catalogue
from validate_vectors import evaluate_vectors


@pytest.fixture(scope='module')
def eph(): return Ephemeris(ROOT/'tests/data/de440-test.bsp')


def epoch(year,month=1,day=1): return Instant.from_calendar(year,month,day,delta_t=ConstantDeltaT(0))


@pytest.fixture(scope='module')
def ci_events(eph): return eph.eclipses(epoch(1990,1,2),epoch(2029,12,31),delta_t=ConstantDeltaT(0))


def test_nasa_complete_ci_enumeration(ci_events):
    first,last=epoch(1990,1,2).tt.value,epoch(2029,12,31).tt.value
    keys=[r for r in catalogue() if first < r['tt_jd'] <= last]
    assert len(keys)==len(ci_events)
    for key,value in zip(keys,ci_events):
        assert (value.body,value.kind)==(key['body'],key['kind'])
        assert abs(value.time.tt.value-key['tt_jd'])*86400 < 60


def test_three_eclipses_in_month_and_two_solar(ci_events):
    events=[v for v in ci_events if v.time.tt.to_calendar().year==2000 and v.time.tt.to_calendar().month==7]
    keys=[r for r in catalogue() if epoch(2000,7,1).tt.value < r['tt_jd'] < epoch(2000,8,1).tt.value]
    assert [v.body for v in events]==[r['body'] for r in keys]==['solar','lunar','solar']


def test_strict_after_and_inclusive_end(eph,ci_events):
    values=[v for v in ci_events if v.time.tt.to_calendar().year==2023]
    for v in values:
        before=Instant.from_tt(v.time.tt.adding_seconds(-0.001),ConstantDeltaT(0))
        assert eph.eclipses(before,v.time,body=v.body,delta_t=ConstantDeltaT(0))==[v]
        assert eph.eclipses(v.time,Instant.from_tt(v.time.tt.adding_seconds(.001),ConstantDeltaT(0)),body=v.body)==[]
        following=getattr(eph,'next_'+v.body+'_eclipse')(v.time)
        assert (following.time.tt.day_number,following.time.tt.hour)>(v.time.tt.day_number,v.time.tt.hour)
        assert abs(following.time.tt.value-v.time.tt.value)>20


def test_next_walk_matches_enumeration(eph,ci_events):
    for body in ('solar','lunar'):
        expected=[v for v in ci_events if v.body==body and 2000 <= v.time.tt.to_calendar().year <= 2001]
        time=epoch(2000)
        for value in expected:
            actual=getattr(eph,'next_'+body+'_eclipse')(time)
            assert actual==value
            time=actual.time


def test_empty_window_and_no_next(eph):
    assert eph.eclipses(epoch(2025),epoch(2025))==[]
    assert eph.next_solar_eclipse(epoch(2025),window_days=1) is None


def test_tt_preserved_with_different_delta_t(eph):
    start,end=epoch(2024),epoch(2025)
    a=eph.eclipses(start,end,delta_t=ConstantDeltaT(0))
    b=eph.eclipses(start,end,delta_t=ConstantDeltaT(300))
    assert [v.time.tt for v in a]==[v.time.tt for v in b]
    for x,y in zip(a,b):
        assert abs((x.time.ut.day_number-y.time.ut.day_number)*86400+(x.time.ut.hour-y.time.ut.hour)*3600-300)<1e-6


@pytest.mark.parametrize('options',[EclipseOptions(scan_step_days=.25),EclipseOptions(scan_step_days=1),EclipseOptions(time_tolerance_seconds=.0001)])
def test_search_step_does_not_skip(eph,options,ci_events):
    values=eph.eclipses(epoch(2000),epoch(2001),options=options,delta_t=ConstantDeltaT(0))
    expected=[v for v in ci_events if v.time.tt.to_calendar().year==2000]
    assert [(v.body,v.kind) for v in values]==[(v.body,v.kind) for v in expected]
    assert all(abs(a.time.tt.value-b.time.tt.value)*86400 <= .011 for a,b in zip(values,expected))


def test_step_whose_multiples_round_down_still_advances(eph):
    # Some k*step/step rounds to just below k here. A separate process lets a stalled scan be killed.
    start,end,step=2449958.4969290737,2450040.118416883,0.8023039779527091
    script=f"""
from nirayana import ConstantDeltaT, EclipseOptions, Ephemeris, Instant
model=ConstantDeltaT(0)
events=Ephemeris({str(ROOT/'tests/data/de440-test.bsp')!r}).eclipses(
    Instant({start!r},model),Instant({end!r},model),options=EclipseOptions(scan_step_days={step!r}),delta_t=model)
for v in events: print(v.body,v.kind,repr(v.time.tt.value))
"""
    try: result=subprocess.run([sys.executable,'-c',script],capture_output=True,text=True,timeout=60)
    except subprocess.TimeoutExpired: pytest.fail('eclipse scan did not finish within 60 seconds')
    assert result.returncode==0,result.stderr
    values=[line.split() for line in result.stdout.splitlines()]
    model=ConstantDeltaT(0)
    expected=eph.eclipses(Instant(start,model),Instant(end,model),delta_t=model)
    assert [v.body for v in expected].count('solar')==1
    assert [(body,kind) for body,kind,_ in values]==[(v.body,v.kind) for v in expected]
    assert all(abs(float(tt)-v.time.tt.value)*86400 <= .011 for (_,_,tt),v in zip(values,expected))


def test_chauvenet_extra_penumbral_2016(eph):
    start,end=epoch(2016,8,17),epoch(2016,8,20)
    assert eph.eclipses(start,end,body='lunar')==[]
    values=eph.eclipses(start,end,body='lunar',options=EclipseOptions(shadow_enlargement='chauvenet'))
    assert len(values)==1 and values[0].kind=='penumbral'


def test_full_kernel_borderline_cases():
    path=os.environ.get('NIRAYANA_DE440')
    if not path: pytest.skip('full DE440 required for published historical shadow cases')
    eph=Ephemeris(path)
    # NASA shadow.html tables 1-4, 1-5 and 1-6; types independent of engine output.
    cases=[(1856,10,13,'partial','total'),(1900,6,13,'penumbral','partial'),
           (1988,3,3,'penumbral','partial'),(2042,9,29,'penumbral','partial'),
           (1864,4,22,None,'penumbral'),(1872,6,21,None,'penumbral'),(1882,10,26,None,'penumbral'),
           (1951,2,21,None,'penumbral'),(2016,8,18,None,'penumbral'),(2042,10,28,None,'penumbral')]
    for year,month,day,danjon,chauvenet in cases:
        start=epoch(year,month,day)
        end=Instant(start.ut.adding_seconds(86400),ConstantDeltaT(0))
        for shadow,kind in [('danjon',danjon),('chauvenet',chauvenet)]:
            events=eph.eclipses(start,end,body='lunar',options=EclipseOptions(shadow_enlargement=shadow))
            assert [v.kind for v in events]==([] if kind is None else [kind])
    event=eph.next_solar_eclipse(epoch(1986,10,1),window_days=5)
    assert event.kind=='hybrid'


@pytest.mark.parametrize('parameter,value',[('scan_step_days',0),('scan_step_days',3),('time_tolerance_seconds',0),
    ('sun_radius_km',math.nan),('earth_flattening',True),('danjon_factor',math.inf),('shadow_enlargement','unknown'),
    ('moon_longitude_offset_arcsec',11),('moon_latitude_offset_arcsec','0')])
def test_invalid_options(parameter,value):
    with pytest.raises(EclipseError): EclipseOptions(**{parameter:value})


def test_input_and_coverage_errors(eph):
    with pytest.raises(EclipseError): eph.eclipses(epoch(2026),epoch(2025))
    with pytest.raises(EclipseError): eph.eclipses(epoch(2025),epoch(2026),body='mars')
    with pytest.raises(EclipseError): eph.next_lunar_eclipse(epoch(2025),window_days=-1)
    for year in [1980,2050]:
        with pytest.raises(SPKCoverageError): eph.eclipses(epoch(year),epoch(year+1))
    with pytest.raises(SPKCoverageError): eph.eclipses(epoch(1990),epoch(1991))


def test_split_tt_constructor():
    date=JulianDate(2451545,12.123456789)
    for model in [ConstantDeltaT(64.25),None]:
        assert Instant.from_tt(date,model).tt==date
    class Oscillating:
        def seconds(self,ut): return 100 if ut==date else 0
    with pytest.raises(TimeError): Instant.from_tt(date,Oscillating())


def key():
    row=next(r for r in catalogue() if r['body']=='solar' and r['tt_jd']>epoch(2024).tt.value)
    return {'id':'canon-next','fn':'solar_eclipse','input':{'after_ut_jd':epoch(2024,4,1).ut.value,'window_days':15},
            'expect':{'greatest_tt_jd':row['tt_jd'],'kind':row['kind']},'conventions':{'delta_t_model':{'kind':'constant','seconds':0}}}


def test_vector_next_enumeration_and_empty(eph):
    row=key()
    rows=[row,{'id':'empty','fn':'lunar_eclipse','input':{'after_ut_jd':epoch(2024).ut.value,'window_days':1},
               'expect':{'status':'no_event'},'conventions':{}},
          {'id':'enum','fn':'solar_eclipse','input':{'after_ut_jd':epoch(2024).ut.value,'end_ut_jd':epoch(2025).ut.value},
           'expect':{'count':2,'events':[{'kind':r['kind'],'tt_jd':r['tt_jd']} for r in catalogue() if r['body']=='solar' and epoch(2024).tt.value<r['tt_jd']<epoch(2025).tt.value]},
           'conventions':{'delta_t_model':{'kind':'constant','seconds':0}}}]
    values=evaluate_vectors(rows,ROOT/'tests/data/de440-test.bsp')
    assert all(v.error<=v.tolerance for v in values)
    rows[2]['expect']['events'].pop();rows[2]['expect']['count']=1
    values=evaluate_vectors([rows[2]],ROOT/'tests/data/de440-test.bsp')
    assert any(v.units=='count' and v.error>0 for v in values)


@pytest.mark.parametrize('changes',[{'bogus':1},{'absolute_tolerance_seconds':-1},{'absolute_tolerance_seconds':True},
    {'absolute_tolerance_seconds':math.nan},{'shadow_rule':'danjon','shadow_enlargement':'danjon'}])
def test_vector_invalid_conventions(changes):
    row=key();row['conventions'].update(changes)
    with pytest.raises(ValueError): evaluate_vectors([row],ROOT/'tests/data/de440-test.bsp')


def test_shared_vectors_are_reproducible():
    from canon_eclipses import vector_rows
    raw=[json.loads(line) for line in (ROOT/'tests/vectors/eclipses-canon.jsonl').read_text().splitlines()]
    assert raw==vector_rows()
    selected=[r for r in raw if 2451544.5 <= r['input']['after_ut_jd'] < 2451910.5]
    values=evaluate_vectors(selected,ROOT/'tests/data/de440-test.bsp')
    assert all(v.error<=v.tolerance for v in values)
