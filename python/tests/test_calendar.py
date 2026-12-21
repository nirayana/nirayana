# SPDX-License-Identifier: MIT
import math
import pytest
from nirayana.calendar import CalendarDate, CalendarError, CalendarSystem, JulianDate


@pytest.mark.parametrize("calendar", list(CalendarSystem))
def test_exact_split_round_trip(calendar):
    # Structural checks, not external astronomical reference keys.
    for year in (-1_000_000, -4801, -400, -1, 0, 1, 100, 400, 1582, 1900, 2000, 2024, 1_000_000):
        for month in range(1, 13):
            for hour in (0.0, 0.1, math.nextafter(0.0, 1.0), 12.0, 23.999999999999996):
                original = CalendarDate(year, month, 1, hour, calendar)
                assert original.to_julian_date().to_calendar(calendar) == original


@pytest.mark.parametrize("calendar", list(CalendarSystem))
def test_adjacent_days_and_weekday_cycle(calendar):
    first = CalendarDate(1999, 12, 31, calendar=calendar).to_julian_date()
    for offset in range(367):
        current = first.adding_seconds(float(offset) * 86400.0)
        assert current.to_calendar(calendar).to_julian_date() == current
        assert current.day_of_week == (first.day_of_week + offset) % 7


@pytest.mark.parametrize("year", (-800, -400, 0, 400, 1600, 2000, 2400))
def test_gregorian_cycle(year):
    first = CalendarDate(year, 1, 1).to_julian_date()
    last = CalendarDate(year + 400, 1, 1).to_julian_date()
    assert last.day_number - first.day_number == 146097
    assert first.day_of_week == last.day_of_week


@pytest.mark.parametrize("args", [(2001, 2, 29), (1900, 2, 29), (2000, 13, 1), (2000, 0, 1), (2000, 1, 0), (2000, 1, 1, 24.0), (2000, 1, 1, math.nan)])
def test_invalid_calendar(args):
    with pytest.raises(CalendarError):
        CalendarDate(*args)


def test_scalar_dates_round_trip():
    for value in (-10000.5, -0.5, 0.0, 0.5, 1721425.5, 2451545.0, 2451545.123456, 3000000.999999):
        assert JulianDate.from_value(value).value == value


def test_offset_normalization():
    original = CalendarDate(2000, 1, 1).to_julian_date()
    prior = original.adding_seconds(-1.0)
    assert prior.day_number == original.day_number - 1
    assert prior.hour == 24.0 - 1.0 / 3600.0
    with pytest.raises(CalendarError):
        original.adding_seconds(math.inf)
