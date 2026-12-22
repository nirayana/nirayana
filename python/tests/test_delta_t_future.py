# SPDX-License-Identifier: MIT
"""Structural checks for the future Delta T join ``match_value_and_rate``.

These tests verify mathematical invariants of the specification: continuity
at the last observation, the closing-gap formula, regime agreement and
UT/TT round trips. They are structural checks, not independent accuracy claims
about future Delta T.
"""
import math

import pytest

from nirayana.calendar import CalendarDate, JulianDate
from nirayana.time import DefaultDeltaT, DeltaTRegime, ExtrapolationJoin, Instant, _remaining_gap

# The last two rows of docs/data/deltat-observed.txt, 12 monthly rows apart.
LAST_DAY = 2461132  # 2026-04-01
LAST_VALUE = 69.1330
YEAR_AGO_DAY = 2460767  # 2025-04-01
YEAR_AGO_VALUE = 69.1471


def _parabola(year: float) -> float:
    centuries = (year - 1825.0) / 100.0
    return -320.0 + (32.5 * centuries) * centuries


def _parabola_rate(year: float) -> float:
    return 2.0 * 32.5 * (year - 1825.0) / 10000.0


def _spec_delta_t(year: float) -> float:
    """The future rule from the specification, computed from the hard-coded rows."""
    y0 = JulianDate(LAST_DAY).decimal_year()
    y1 = JulianDate(YEAR_AGO_DAY).decimal_year()
    rate = (LAST_VALUE - YEAR_AGO_VALUE) / (y0 - y1)
    gap = LAST_VALUE - _parabola(y0)
    gap_rate = rate - _parabola_rate(y0)
    fading = (gap_rate + gap / 1000.0) / (1.0 / 1000.0 - 1.0 / 20.0)
    return _parabola(year) + (gap - fading) * math.exp((y0 - year) / 1000.0) + fading * math.exp((y0 - year) / 20.0)


def test_match_value_and_rate_is_the_default():
    model = DefaultDeltaT()
    assert model.extrapolation_join == ExtrapolationJoin.MATCH_VALUE_AND_RATE
    assert model.extrapolation_join.value == "match_value_and_rate"
    assert ExtrapolationJoin.MATCH_VALUE_AND_RATE.value == "match_value_and_rate"
    assert ExtrapolationJoin("match_value_and_rate") is ExtrapolationJoin.MATCH_VALUE_AND_RATE
    assert DefaultDeltaT(extrapolation_join="match_value_and_rate").extrapolation_join is ExtrapolationJoin.MATCH_VALUE_AND_RATE


def test_value_and_rate_continuity_at_last_observation():
    model = DefaultDeltaT()
    endpoint = CalendarDate(2026, 4, 1).to_julian_date()
    assert endpoint.day_number == LAST_DAY
    at = model.seconds(endpoint)
    assert at == LAST_VALUE
    just_after = endpoint.adding_seconds(1.0)
    assert model.regime(just_after) == DeltaTRegime.FUTURE_EXTRAPOLATION
    assert abs(model.seconds(just_after) - at) < 1e-6
    y0 = JulianDate(LAST_DAY).decimal_year()
    y1 = JulianDate(YEAR_AGO_DAY).decimal_year()
    observed_rate = (LAST_VALUE - YEAR_AGO_VALUE) / (y0 - y1)
    a = endpoint.adding_seconds(86400.0)
    b = endpoint.adding_seconds(2.0 * 86400.0)
    finite_difference = (model.seconds(b) - model.seconds(a)) / (b.decimal_year() - a.decimal_year())
    assert abs(finite_difference - observed_rate) < 1e-3
    assert abs(finite_difference - _parabola_rate(y0)) > 1.0


@pytest.mark.parametrize("year,month,day", [(2027, 1, 1), (2030, 1, 1), (2050, 6, 15), (2100, 1, 1), (2500, 1, 1)])
def test_future_formula_matches_specification(year, month, day):
    model = DefaultDeltaT()
    ut = CalendarDate(year, month, day).to_julian_date()
    assert model.regime(ut) == DeltaTRegime.FUTURE_EXTRAPOLATION
    assert abs(model.seconds(ut) - _spec_delta_t(ut.decimal_year())) < 1e-9


def test_gap_to_published_parabola_decays_monotonically():
    model = DefaultDeltaT()
    raw = DefaultDeltaT(extrapolation_join=ExtrapolationJoin.PUBLISHED_UNSHIFTED)
    previous = math.inf
    for year in (2030, 2100, 2500, 3000, 5000, 9000):
        ut = CalendarDate(year, 1, 1).to_julian_date()
        difference = abs(model.seconds(ut) - raw.seconds(ut))
        assert difference < previous
        previous = difference
    assert previous < 1.0


@pytest.mark.parametrize("gap,gap_rate", [(257.5, -1.32), (257.5, 0.7), (-40.0, -0.9), (-40.0, 0.9), (0.0, 1.0)])
def test_gap_closes_whatever_the_observed_rate(gap, gap_rate):
    # A rate faster than the parabola's must not make the gap grow without limit.
    assert _remaining_gap(gap, gap_rate, 0.0) == pytest.approx(gap, abs=1e-12)
    step = 1e-4
    slope = (_remaining_gap(gap, gap_rate, step) - _remaining_gap(gap, gap_rate, -step)) / (2.0 * step)
    assert slope == pytest.approx(gap_rate, abs=1e-6)
    bound = abs(gap) + 25.0 * (abs(gap_rate) + abs(gap) / 1000.0)
    assert all(abs(_remaining_gap(gap, gap_rate, float(years))) <= bound for years in range(0, 5000, 10))
    assert abs(_remaining_gap(gap, gap_rate, 20000.0)) < 1e-5


@pytest.mark.parametrize("year,month,day", [(2027, 1, 1), (2200, 6, 15), (2500, 1, 1)])
def test_legacy_joins_keep_their_formulas(year, month, day):
    ut = CalendarDate(year, month, day).to_julian_date()
    year_value = ut.decimal_year()
    y0 = JulianDate(LAST_DAY).decimal_year()
    endpoint = DefaultDeltaT(extrapolation_join=ExtrapolationJoin.MATCH_ENDPOINT)
    unshifted = DefaultDeltaT(extrapolation_join=ExtrapolationJoin.PUBLISHED_UNSHIFTED)
    assert unshifted.seconds(ut) == _parabola(year_value)
    assert endpoint.seconds(ut) == _parabola(year_value) + (LAST_VALUE - _parabola(y0))


def test_ancient_legacy_joins_keep_their_formulas():
    ut = CalendarDate(-1000, 1, 1).to_julian_date()
    endpoint = DefaultDeltaT(extrapolation_join=ExtrapolationJoin.MATCH_ENDPOINT)
    assert endpoint.seconds(ut) == _parabola(ut.decimal_year()) + (20371.848 - _parabola(-720.0))
    unshifted = DefaultDeltaT(extrapolation_join=ExtrapolationJoin.PUBLISHED_UNSHIFTED)
    assert unshifted.seconds(ut) == _parabola(ut.decimal_year())


def test_last_supported_year_is_the_published_parabola():
    ut = CalendarDate(1_000_000, 1, 1).to_julian_date()
    assert DefaultDeltaT().seconds(ut) == _parabola(ut.decimal_year())


@pytest.mark.parametrize("year,month,day", [(-720, 1, 1), (1800, 6, 15), (2000, 1, 1), (2010, 7, 4), (2026, 4, 1)])
def test_all_joins_agree_in_historical_and_observed_regimes(year, month, day):
    ut = CalendarDate(year, month, day).to_julian_date()
    joins = [ExtrapolationJoin.MATCH_VALUE_AND_RATE, ExtrapolationJoin.MATCH_ENDPOINT, ExtrapolationJoin.PUBLISHED_UNSHIFTED]
    values = [DefaultDeltaT(extrapolation_join=join).seconds(ut) for join in joins]
    assert values[0] == values[1] == values[2]


@pytest.mark.parametrize("year,month,day", [(-1000, 1, 1), (-800, 6, 15), (-721, 12, 31)])
def test_new_join_matches_endpoint_before_minus_720(year, month, day):
    ut = CalendarDate(year, month, day).to_julian_date()
    assert DefaultDeltaT().regime(ut) == DeltaTRegime.ANCIENT_EXTRAPOLATION
    new = DefaultDeltaT().seconds(ut)
    endpoint = DefaultDeltaT(extrapolation_join=ExtrapolationJoin.MATCH_ENDPOINT).seconds(ut)
    assert new == endpoint


@pytest.mark.parametrize("year,month,day,hour", [(2026, 4, 1, 0.0), (2030, 1, 1, 0.0), (2200, 6, 15, 12.0), (2500, 3, 1, 6.5), (3500, 1, 1, 18.0)])
def test_future_instant_round_trips_through_tt(year, month, day, hour):
    instant = Instant.from_calendar(year, month, day, hour)
    recovered = Instant.from_tt(instant.tt)
    assert recovered.tt == instant.tt
    assert abs(recovered.delta_t_seconds - instant.delta_t_seconds) < 1e-6
    drift = (recovered.ut.day_number - instant.ut.day_number) * 86400.0 + (recovered.ut.hour - instant.ut.hour) * 3600.0
    assert abs(drift) < 1e-5


def test_delta_t_in_2030_stays_near_last_observation():
    ut = CalendarDate(2030, 1, 1).to_julian_date()
    assert abs(DefaultDeltaT().seconds(ut) - LAST_VALUE) < 1.0
