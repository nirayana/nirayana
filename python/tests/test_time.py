# SPDX-License-Identifier: MIT
from dataclasses import FrozenInstanceError
import math
import pytest
from nirayana.calendar import CalendarDate, JulianDate
from nirayana.time import ConstantDeltaT, DefaultDeltaT, DeltaTRegime, ExtrapolationJoin, Instant, TimeError


def test_constant_override_and_split_precision():
    ut = CalendarDate(2000, 1, 1, 12.123456789).to_julian_date()
    instant = Instant(ut, ConstantDeltaT(100.0))
    assert instant.ut == ut
    assert instant.delta_t_seconds == 100.0
    assert abs((instant.tt.hour - ut.hour) * 3600.0 - 100.0) < 1e-10
    assert instant.tdb == instant.tt.adding_seconds(instant.tdb_minus_tt_seconds)
    assert 0.0 < abs(instant.tdb_minus_tt_seconds) < 0.002
    with pytest.raises(FrozenInstanceError):
        instant.ut = instant.tt


def test_calendar_instant_and_scalar_agree():
    direct = Instant.from_calendar(2000, 1, 1, 12.0, delta_t=ConstantDeltaT(0.0))
    scalar = Instant(direct.ut.value, ConstantDeltaT(0.0))
    assert direct == scalar


@pytest.mark.parametrize("year,regime", [(-1000, DeltaTRegime.ANCIENT_EXTRAPOLATION), (1800, DeltaTRegime.HISTORICAL_SPLINE), (2000, DeltaTRegime.OBSERVED), (2200, DeltaTRegime.FUTURE_EXTRAPOLATION)])
def test_regimes_are_explicit(year, regime):
    ut = CalendarDate(year, 1, 1).to_julian_date()
    assert DefaultDeltaT().regime(ut) == regime
    assert math.isfinite(DefaultDeltaT().seconds(ut))


def test_matched_extrapolation_preserves_endpoint_continuity():
    model = DefaultDeltaT()
    for date in (CalendarDate(-720, 1, 1), CalendarDate(2026, 4, 1)):
        endpoint = date.to_julian_date()
        at = model.seconds(endpoint)
        assert abs(model.seconds(endpoint.adding_seconds(-1.0)) - at) < 0.001
        assert abs(model.seconds(endpoint.adding_seconds(1.0)) - at) < 0.001


def test_extrapolation_choice_and_handoff_are_effective():
    date = CalendarDate(2200, 1, 1).to_julian_date()
    shifted = DefaultDeltaT().seconds(date)
    raw = DefaultDeltaT(ExtrapolationJoin.PUBLISHED_UNSHIFTED).seconds(date)
    assert shifted != raw
    later = DefaultDeltaT(observation_start=CalendarDate(2010, 1, 1).to_julian_date())
    earlier = CalendarDate(2000, 1, 1).to_julian_date()
    assert later.regime(earlier) == DeltaTRegime.HISTORICAL_SPLINE
    assert later.seconds(earlier) != DefaultDeltaT().seconds(earlier)
    with pytest.raises(TimeError):
        DefaultDeltaT(observation_start=CalendarDate(2020, 1, 1).to_julian_date())
    with pytest.raises(TimeError):
        DefaultDeltaT(extrapolation_join="unknown")


def test_linear_observed_interpolation():
    model = DefaultDeltaT()
    start = CalendarDate(2000, 1, 1).to_julian_date()
    finish = CalendarDate(2000, 2, 1).to_julian_date()
    middle = start.adding_seconds(float(finish.day_number - start.day_number) * 43200.0)
    assert model.seconds(middle) == (model.seconds(start) + model.seconds(finish)) / 2.0


def test_nonfinite_model_fails():
    class InvalidModel:
        def seconds(self, ut):
            return math.nan
    with pytest.raises(TimeError):
        ConstantDeltaT(math.inf)
    with pytest.raises(TimeError):
        Instant(CalendarDate(2000, 1, 1).to_julian_date(), InvalidModel())


def test_small_negative_offset_remains_normalized():
    date = CalendarDate(2000, 1, 1).to_julian_date().adding_seconds(-1e-13)
    assert 0.0 <= date.hour < 24.0


def test_handoff_uses_split_precision_and_instant_cannot_be_reinitialized():
    first = CalendarDate(1973, 2, 1).to_julian_date()
    before = JulianDate(first.day_number - 1, math.nextafter(24.0, 0.0))
    assert before.value == first.value
    assert DefaultDeltaT().regime(before) == DeltaTRegime.HISTORICAL_SPLINE
    assert DefaultDeltaT().regime(first) == DeltaTRegime.OBSERVED
    instant = Instant(first)
    with pytest.raises(TimeError):
        instant.__init__(before)
    assert instant.ut == first
