# SPDX-License-Identifier: MIT
"""Consumer API and predictive-series invariants; existing keys supply accuracy."""
from dataclasses import replace
from pathlib import Path
import pytest
from nirayana import (Ephemeris, Instant, Observer, EventOptions, ConstantDeltaT,
                      earth_orientation, SPKCoverageError)

ROOT=Path(__file__).resolve().parents[2]

@pytest.fixture(scope='module')
def eph(): return Ephemeris(ROOT/'tests/data/de440-test.bsp')

def seconds(a,b):
    return (a.ut.day_number-b.ut.day_number)*86400+(a.ut.hour-b.ut.hour)*3600


def test_kernel_independent_orientation_and_public_cusps():
    import erfa
    import math
    for year in (1800,2000,2200):
        t=Instant.from_calendar(year,1,1)
        o=t.earth_orientation()
        assert o==earth_orientation(t)
        assert 20 < o.mean_obliquity < 25
        assert abs(o.true_obliquity-o.mean_obliquity-o.nutation_obliquity)<1e-13
        expected=erfa.nut06a(*t.tt.parts)
        assert abs(o.nutation_longitude-float(expected[0])*180/math.pi)<1e-15
        a=t.angles(latitude=45,longitude=0)
        assert len(a.whole_sign_cusps)==12
        assert a.whole_sign_cusps==tuple((30*(int(a.ascendant//30)+i))%360 for i in range(12))


@pytest.mark.parametrize('body',['solar','lunar'])
def test_next_eclipse_accepts_multi_year_window(eph,body):
    t=Instant.from_calendar(2000,1,1)
    method=getattr(eph,'next_'+body+'_eclipse')
    assert method(t,window_days=730)==method(t)
    with pytest.raises(SPKCoverageError):
        method(Instant.from_calendar(2029,1,1),window_days=730)


@pytest.mark.parametrize('latitude,longitude,options',[
    (0,0,EventOptions()),(45,0,EventOptions()),(60,175,EventOptions()),
    (-45,-175,EventOptions(disc='center',refraction='none')),
    (64.1466,-21.9426,EventOptions()),(-78.4645,106.8375,EventOptions()),
    (45,0,EventOptions(horizon_degrees=20)),
    (45,0,EventOptions(rotation_radians_per_second=0))])
def test_prediction_matches_original_search_and_altitude(eph,latitude,longitude,options):
    start=Instant.from_calendar(2025,6,15)
    observer=Observer(latitude,longitude)
    fast=eph.rise_set_series('sun',start,9,observer,options=options)
    slow=eph.rise_set_series('sun',start,9,observer,options=replace(options,search_strategy='scan'))
    for a,b in zip(fast,slow):
        for first,second in [(a.rise,b.rise),(a.set,b.set)]:
            assert (first.status,first.reason)==(second.status,second.reason)
            if first.time:
                assert abs(seconds(first.time,second.time))<=options.time_tolerance_seconds
                center,limb,clearance=eph.event_altitude('sun',first.time,observer,options)
                assert abs(clearance)<1e-8
                assert -90<=center<=90 and limb>=0
            if latitude in (64.1466,-78.4645) or options.horizon_degrees==20 or options.rotation_radians_per_second==0:
                assert first==second


def test_lunar_and_custom_clock_batches_retain_scan(eph):
    class Clock:
        def seconds(self,ut): return 69.0
    for body,model in [('moon',ConstantDeltaT(69)),('sun',Clock())]:
        start=Instant.from_calendar(2025,1,1)
        observer=Observer(45,0)
        a=eph.rise_set_series(body,start,8,observer,delta_t=model)
        b=eph.rise_set_series(body,start,8,observer,delta_t=model,options=EventOptions(search_strategy='scan'))
        assert a==b


def test_event_window_edge_uses_original_search(eph):
    observer=Observer(45,0)
    t=Instant.from_calendar(2025,3,21)
    rise=eph.next_rise('sun',t,observer).time
    for shift in (-1,0,1):
        start=Instant(rise.ut.adding_seconds(shift),ConstantDeltaT(rise.delta_t_seconds))
        a=eph.rise_set_series('sun',start,1,observer)
        b=eph.rise_set_series('sun',start,1,observer,options=EventOptions(search_strategy='scan'))
        assert a==b
