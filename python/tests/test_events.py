# SPDX-License-Identifier: MIT
"""Window topology, topocentric physics, coverage and strict event-vector contracts."""
from dataclasses import replace
import math
from pathlib import Path
import sys
import pytest
from nirayana import (Ephemeris, Instant, Observer, EventOptions, EventError,
                      ConstantDeltaT, SPKCoverageError, KernelCoverage)
from nirayana.events import search_events, horizon_threshold

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from validate_vectors import evaluate_vectors, failed, markdown_report

@pytest.fixture(scope='module')
def eph(): return Ephemeris(ROOT/'tests/data/de440-test.bsp')

def epoch(month=3,day=21,hour=0):
    return Instant.from_calendar(2026,month,day,hour,delta_t=ConstantDeltaT(69))

def shifted(t,seconds): return Instant(t.ut.adding_seconds(seconds),ConstantDeltaT(t.delta_t_seconds))

def elapsed(a,b): return (a.ut.day_number-b.ut.day_number)*86400+(a.ut.hour-b.ut.hour)*3600

@pytest.mark.parametrize('body',['sun','moon'])
@pytest.mark.parametrize('latitude',[0,45,-45,60,-60,80,-80,90,-90])
def test_statuses_and_crossing_directions(eph,body,latitude):
    start=epoch(6); observer=Observer(latitude,0)
    pair=search_events(eph,body,start,observer)
    sampled=[eph.event_altitude(body,shifted(start,i*900),observer)[2] for i in range(97)]
    for kind,result in zip(('rise','set'),pair):
        if result.status=='event':
            assert 0 < elapsed(result.time,start) <= 86400
            assert abs(eph.event_altitude(body,result.time,observer)[2]) < 1e-7
            a=eph.event_altitude(body,shifted(result.time,-1),observer)[2]
            b=eph.event_altitude(body,shifted(result.time,1),observer)[2]
            assert (a<0<b) if kind=='rise' else (a>0>b)
        elif result.status=='always_above': assert min(sampled)>0
        elif result.status=='always_below': assert max(sampled)<0
        else:
            assert result.reason=='opposite_event_only'
            assert min(sampled)<0<max(sampled)


def test_opposite_crossing_cannot_be_circumpolar(eph):
    observer=Observer(45,0); start=epoch()
    rise,setting=search_events(eph,'moon',start,observer)
    start=shifted(rise.time,60)
    window=(elapsed(setting.time,start)+3600)/86400
    value=eph.next_rise('moon',start,observer,window_days=window)
    assert (value.status,value.reason)==('no_event','opposite_event_only')
    assert eph.event_altitude('moon',start,observer)[2]>0
    assert eph.event_altitude('moon',shifted(start,window*86400),observer)[2]<0


def test_tangent_and_close_pair(eph):
    observer=Observer(66.56,0); start=epoch(6,20,12)
    options=EventOptions(disc='center',refraction='none')
    def altitude(seconds): return eph.event_altitude('sun',shifted(start,seconds),observer,options)[0]
    # Ternary minimisation is independent of the search's finite-difference roots.
    low,high=40000.,47000.
    for _ in range(65):
        a,b=(2*low+high)/3,(low+2*high)/3
        if altitude(a)<altitude(b): high=b
        else: low=a
    tangent=altitude((low+high)/2)
    pair=search_events(eph,'sun',start,observer,options=replace(options,horizon_degrees=tangent))
    assert all((r.status,r.reason)==('no_event','tangency') for r in pair)
    close=replace(options,horizon_degrees=tangent+0.001)
    rise,setting=search_events(eph,'sun',start,observer,options=close)
    assert rise.status==setting.status=='event'
    assert 0<elapsed(rise.time,setting.time)<600
    fine=search_events(eph,'sun',start,observer,options=replace(close,scan_step_seconds=60))
    assert abs(elapsed(rise.time,fine[0].time))<1e-4
    assert abs(elapsed(setting.time,fine[1].time))<1e-4


def test_exclusive_start_inclusive_end(eph):
    observer=Observer(0,0); start=epoch()
    rise=eph.next_rise('sun',start,observer).time
    # Root numerical tolerance is explicit: a returned root restarts past itself.
    again=eph.next_rise('sun',rise,observer,window_days=0.2)
    assert again.status=='always_above'
    end=eph.next_rise('sun',start,observer,window_days=elapsed(rise,start)/86400)
    assert end.status=='event'
    assert abs(elapsed(end.time,rise))<1e-4


def test_batch_and_missing_moonrise_day(eph):
    observer=Observer(45,0); start=epoch(3,1)
    days=eph.rise_set_series('moon',start,31,observer,delta_t=ConstantDeltaT(69))
    missing=[d for d in days if d.rise.status=='no_event']
    assert missing
    for d in missing:
        assert d.rise.reason=='opposite_event_only' and d.set.status=='event'
    for d in days[:2]:
        assert d.rise==eph.next_rise('moon',d.start,observer)
        assert d.set==eph.next_set('moon',d.start,observer)


def test_explicit_refraction_elevation_and_parallax(eph):
    observer=Observer(45,0); t=epoch()
    vacuum=EventOptions(refraction='none'); zero=EventOptions(pressure_hpa=0)
    assert eph.next_rise('sun',t,observer,options=zero)==eph.next_rise('sun',t,observer,options=vacuum)
    center=EventOptions(disc='center',refraction='none')
    lunar=eph.event_altitude('moon',t,observer,center)[0]
    geo=eph.position('moon',t,frame='equatorial')
    h=math.radians(t.sidereal_time()*15-geo.longitude); d=math.radians(geo.latitude)
    geocentric=math.degrees(math.asin((math.sin(d)+math.cos(d)*math.cos(h))/math.sqrt(2)))
    assert 0.1<geocentric-lunar<1.2
    high=Observer(45,0,2000)
    assert horizon_threshold(high,EventOptions(horizon_dip=True))<horizon_threshold(high,EventOptions())
    assert horizon_threshold(high,EventOptions(pressure_model='standard_atmosphere'))>horizon_threshold(high,EventOptions())
    assert Observer(45,400)==Observer(45,40)

@pytest.mark.parametrize('kwargs',[{'pressure_hpa':-1},{'temperature_c':float('nan')},
    {'disc':'bad'},{'refraction':'standard'},{'scan_step_seconds':7200},{'horizon_dip':1}])
def test_invalid_event_controls(kwargs):
    with pytest.raises(EventError): EventOptions(**kwargs)


def test_coverage_all_entry_points(eph):
    outside=Instant.from_calendar(1980,1,1); observer=Observer(0,0)
    calls=[lambda:eph.state(399,399,at=outside),lambda:eph.position('sun',outside),lambda:eph.position('mean_node',outside),
        lambda:eph.position('sun',outside,origin='heliocentric'),lambda:eph.positions([],outside),
        lambda:eph.next_rise('sun',outside,observer),lambda:eph.next_set('moon',outside,observer),
        lambda:eph.event_altitude('sun',outside,observer),
        lambda:eph.rise_set_series('sun',outside,1,observer)]
    for call in calls:
        with pytest.raises(SPKCoverageError,match='1990-01-01.*2030-01-01'): call()
    with pytest.raises(SPKCoverageError):
        eph.next_rise('sun',Instant.from_calendar(2029,12,31),observer,window_days=2)


def test_coverage_retains_gaps():
    from types import SimpleNamespace
    segments=[SimpleNamespace(target=t,start_seconds=a,end_seconds=b)
              for t,a,b in [(1,0,10),(1,10,20),(1,30,40),(2,5,35)]]
    assert KernelCoverage.from_segments(segments).intervals==((5,20),(30,35))


def test_coverage_beyond_the_calendar_is_still_a_coverage_error():
    coverage=KernelCoverage(((1e15,2e15),))
    assert coverage.description=='1000000000000000.0 TDB seconds through 2000000000000000.0 TDB seconds'
    with pytest.raises(SPKCoverageError):
        coverage.require(Instant(2451545))


def test_event_vector_contract(eph):
    # Structural runner test uses a synthetic adapter, never a scientific key.
    class Adapter:
        def next_rise(self,*args,**kwargs):
            assert kwargs['delta_t'].value==100
            assert kwargs['options'].pressure_hpa==0
            from nirayana import EventResult
            return EventResult('no_event',reason='opposite_event_only')
    from validate_vectors import evaluate_event
    row={'id':'contract','fn':'rise','input':{'body':'moon','after_ut_jd':2451545,
        'latitude':70,'longitude':0,'elevation_m':1000,'window_days':1},
        'conventions':{'delta_t_model':{'kind':'constant','seconds':100},'pressure_hpa':0},
        'expect':{'status':'no_event','reason':'opposite_event_only'}}
    values=evaluate_event(Adapter(),row)
    assert not any(failed(x) for x in values)
    assert 'Events moon, abs(latitude)>=60' in markdown_report(values)
    for change in [{'expect':{'status':'no_event'}},{'conventions':{'refraction':'typo'}},
                   {'conventions':{'ignored':1}}]:
        with pytest.raises((ValueError,TypeError)): evaluate_event(Adapter(),dict(row,**change))
    with pytest.raises(ValueError,match='unsupported vector function'):
        evaluate_vectors([dict(row,fn='typo')],ROOT/'tests/data/de440-test.bsp')


def test_independent_jpl_horizon_events():
    from validate_vectors import load_vectors
    rows=load_vectors([ROOT/'tests/vectors/events-horizons.jsonl'])
    measurements=evaluate_vectors(rows,ROOT/'tests/data/de440-test.bsp')
    assert len(rows)>100
    assert not any(failed(x) for x in measurements)


def test_recorded_usno_minute_data():
    from usno_events import check
    rows=check(ROOT/'tests/references/usno-m4.json',ROOT/'tests/data/de440-test.bsp')
    assert len(rows)==62
    # Published minute rounding plus explicitly different solar-radius convention.
    assert all(row['status']=='event' and abs(row['error_seconds'])<40 for row in rows)


def test_vector_latitude_tolerance_and_status_are_independent():
    from nirayana import EventResult
    from validate_vectors import evaluate_event
    class Adapter:
        def next_rise(self,*args,**kwargs): return EventResult('always_below')
        def event_altitude(self,*args): return (0.,0.,0.)
    row={'id':'status-gap','fn':'rise','input':{'body':'sun','after_ut_jd':2451545,
        'latitude':60,'longitude':0,'elevation_m':0,'window_days':1},
        'conventions':{'delta_t_model':{'kind':'constant','seconds':64}},
        'expect':{'status':'event','ut_jd':2451545.25}}
    values=evaluate_event(Adapter(),row)
    assert values[0].error==1 and values[1].error==0
    assert any(failed(x) for x in values)
    row['input']['latitude']=45
    assert math.isinf(evaluate_event(Adapter(),row)[1].error)
    row['expect']['ut_jd']=2451545
    with pytest.raises(ValueError,match='expected event must lie'): evaluate_event(Adapter(),row)


def test_invalid_result_states():
    from nirayana import EventResult
    for kwargs in [dict(status='event'),dict(status='no_event'),dict(status='typo'),
                   dict(status='always_above',reason='tangency')]:
        with pytest.raises(EventError): EventResult(**kwargs)


@pytest.mark.parametrize('year',[1200,1980,2050,2800])
def test_angles_and_sidereal_time_are_kernel_independent(eph,year):
    from nirayana import angles,angle_series,sidereal_time
    t=Instant.from_calendar(year,1,1)
    result=angles(t,latitude=45,longitude=0)
    assert result==t.angles(latitude=45,longitude=0)==eph.angles(t,latitude=45,longitude=0)
    assert eph.angle_series([t],latitude=45,longitude=0)==angle_series([t],latitude=45,longitude=0)
    assert eph.sidereal_time(t)==t.sidereal_time()==sidereal_time(t)
    with pytest.raises(SPKCoverageError): eph.position('sun',t)
    with pytest.raises(SPKCoverageError): eph.next_rise('sun',t,Observer(45,0))


@pytest.mark.parametrize('latitude,unit,tolerance',[(45,'s',9),(60,'arcsec (altitude)',70)])
def test_explicit_vector_tolerances(latitude,unit,tolerance):
    from validate_vectors import evaluate_event
    from nirayana import EventResult
    t=Instant(2451545.25,ConstantDeltaT(64))
    class Adapter:
        def next_rise(self,*args,**kwargs): return EventResult('event',shifted(t,5))
        def event_altitude(self,*args): return (0.,0.,50/3600)
    row={'id':'override','fn':'rise','input':{'body':'sun','after_ut_jd':2451545,
        'latitude':latitude,'longitude':0,'elevation_m':0,'window_days':1},
        'conventions':{'delta_t_model':{'kind':'constant','seconds':64},
            'absolute_tolerance_seconds':9,'absolute_tolerance_arcsec':70},
        'expect':{'status':'event','ut_jd':2451545.25}}
    items=evaluate_event(Adapter(),row)
    assert items[-1].units==unit and items[-1].tolerance==tolerance
    assert not any(failed(x) for x in items)
    for field in ['absolute_tolerance_seconds','absolute_tolerance_arcsec']:
        for invalid in [-1,float('nan'),float('inf'),True,'2']:
            bad=dict(row,conventions=dict(row['conventions'],**{field:invalid}))
            with pytest.raises(ValueError): evaluate_event(Adapter(),bad)


def test_root_refinement_preserves_model_and_reuses_samples(eph,monkeypatch):
    from nirayana import events
    original=events.prepared_altitude; counts=[]
    def tracked(*a):
        counts.append(a[2].ut)
        return original(*a)
    monkeypatch.setattr(events,'prepared_altitude',tracked)
    start=Instant.from_calendar(2025,3,21); location=Observer(45,0)
    fast=events.search_events(eph,'sun',start,location)
    assert len(counts)==len(set(counts))
    assert len(counts)<120
    # Alternate bisection on the same physical model is an independent search path.
    monkeypatch.setattr(events,'bracket_root',events.bisect)
    slow=events.search_events(eph,'sun',start,location)
    for a,b in zip(fast,slow):
        assert a.status==b.status
        assert abs(elapsed(a.time,b.time))<2e-6


@pytest.mark.skip(reason="comparison vectors are held outside this release")
def test_supplied_m4_numeric_keys_and_explicit_profile():
    import os
    from m4_reference import supplied_rows,comparison_rows,in_coverage
    kernel=Path(os.environ.get('NIRAYANA_DE440',ROOT/'tests/data/de440-test.bsp'))
    all_rows=supplied_rows();rows=in_coverage(all_rows,kernel)
    assert len(all_rows)==444 and rows
    original=evaluate_vectors(rows,kernel)
    by_id={row['id']:row for row in rows}
    for item in original:
        if failed(item):
            row=by_id[item.identifier.rsplit('.',1)[0]]
            assert item.function in ('rise','set') and item.units in ('s','arcsec (altitude)')
            assert row['conventions'].get('refraction')=='bennett'
    adjusted=evaluate_vectors(comparison_rows(rows,10,60),kernel)
    assert not any(failed(item) for item in adjusted)
    # Bounds are a comparison-only overlay; never alter the pinned numeric files.
    assert all('absolute_tolerance_seconds' not in row['conventions'] for row in all_rows if row['fn'] in ('rise','set'))
