# SPDX-License-Identifier: MIT
"""Day-specific conditioning and scan invariants, not independent accuracy keys."""
from pathlib import Path
import pytest
from nirayana import Ephemeris, Instant, Observer, EventOptions
import nirayana.events as events

ROOT=Path(__file__).resolve().parents[2]


@pytest.mark.parametrize('latitude,month,predicts',[
    (60.17,6,True),(64.1466,3,True),(64.1466,6,False),
    (69.6492,3,True),(69.6492,6,False),(69.6492,12,False),
    (-78.4645,9,True),(-78.4645,12,False),(90,3,False),(-90,9,False)])
def test_conditioning_changes_by_day(latitude,month,predicts,monkeypatch):
    eph=Ephemeris(ROOT/'tests/data/de440-test.bsp')
    observer=Observer(latitude,0)
    start=Instant.from_calendar(2025,month,21)
    decisions=[]
    original=events.solar_crossings
    def recorded(*a,**kw):
        value=original(*a,**kw)
        decisions.append(value is not None)
        return value
    monkeypatch.setattr(events,'solar_crossings',recorded)
    fast=eph.rise_set_series('sun',start,2,observer)
    assert decisions==[predicts,predicts]
    scan=eph.rise_set_series('sun',start,2,observer,options=EventOptions(search_strategy='scan'))
    for first,last in zip(fast,scan):
        for a,b in [(first.rise,last.rise),(first.set,last.set)]:
            assert (a.status,a.reason)==(b.status,b.reason)
            if a.time:
                difference=(a.time.ut.day_number-b.time.ut.day_number)*86400+(a.time.ut.hour-b.time.ut.hour)*3600
                assert abs(difference)<=1e-6
            if not predicts: assert a==b


def test_prior_day_seeds_cannot_bypass_conditioning():
    eph=Ephemeris(ROOT/'tests/data/de440-test.bsp')
    from nirayana import DefaultDeltaT
    geometry=events.EventGeometry.prepare(Observer(64.1466,0),EventOptions())
    # A plausible pair of seeds is still rejected at the summer solstice.
    t=Instant.from_calendar(2025,6,21)
    assert events.solar_crossings(eph,t,geometry,DefaultDeltaT(),[7200,79200]) is None
