# SPDX-License-Identifier: MIT
"""Proleptic calendars and a decimal-hour-preserving Julian date."""
from dataclasses import dataclass
from enum import Enum
import math


class CalendarError(ValueError):
    """An invalid calendar field or unsupported Julian date."""


class CalendarSystem(str, Enum):
    GREGORIAN = "gregorian"
    JULIAN = "julian"


def _system(value: CalendarSystem | str) -> CalendarSystem:
    try:
        return CalendarSystem(value)
    except (ValueError, TypeError) as exc:
        raise CalendarError("calendar must be 'gregorian' or 'julian'") from exc


def _year_start(year: int, calendar: CalendarSystem) -> int:
    prior = year - 1
    result = 365 * prior + prior // 4
    if calendar == CalendarSystem.GREGORIAN:
        return 1721426 + result - prior // 100 + prior // 400
    return 1721424 + result


def _month_days(year: int, month: int, calendar: CalendarSystem) -> int:
    if month == 2:
        leap = year % 4 == 0 and (
            calendar == CalendarSystem.JULIAN or year % 100 != 0 or year % 400 == 0
        )
        return 29 if leap else 28
    return 30 if month in (4, 6, 9, 11) else 31


@dataclass(frozen=True)
class CalendarDate:
    year: int
    month: int
    day: int
    hour: float = 0.0
    calendar: CalendarSystem = CalendarSystem.GREGORIAN

    def __post_init__(self) -> None:
        object.__setattr__(self, "calendar", _system(self.calendar))
        if any(type(x) is not int for x in (self.year, self.month, self.day)):
            raise CalendarError("year, month, and day must be integers")
        if not -1_000_000 <= self.year <= 1_000_000:
            raise CalendarError("year must be in -1000000...1000000")
        if not 1 <= self.month <= 12:
            raise CalendarError("month must be in 1...12")
        if not 1 <= self.day <= _month_days(self.year, self.month, self.calendar):
            raise CalendarError("day is invalid for the selected month and calendar")
        if not math.isfinite(self.hour) or not 0.0 <= self.hour < 24.0:
            raise CalendarError("decimal hour must be finite and in [0, 24)")

    def to_julian_date(self) -> "JulianDate":
        day_number = _year_start(self.year, self.calendar)
        for month in range(1, self.month):
            day_number += _month_days(self.year, month, self.calendar)
        return JulianDate(day_number + self.day - 1, self.hour)

    @property
    def day_of_week(self) -> int:
        """Monday=0 through Sunday=6."""
        return self.to_julian_date().day_of_week


@dataclass(frozen=True)
class JulianDate:
    """Integer noon day number and decimal hours since preceding midnight.

    The represented JD is day_number - 0.5 + hour / 24. The split form keeps
    a calendar input's hour exactly; combining into ``value`` rounds to binary64.
    """
    day_number: int
    hour: float = 0.0

    def __post_init__(self) -> None:
        if type(self.day_number) is not int or not -364_000_000 <= self.day_number <= 368_000_000:
            raise CalendarError("Julian day number is outside the supported calendar range")
        if not math.isfinite(self.hour) or not 0.0 <= self.hour < 24.0:
            raise CalendarError("decimal hour must be finite and in [0, 24)")

    @classmethod
    def from_value(cls, value: float) -> "JulianDate":
        if not math.isfinite(value) or not -364_000_000 <= value <= 368_000_000:
            raise CalendarError("Julian date must be finite and within the calendar range")
        whole = math.floor(value)
        fraction = value - whole
        day_number = whole if fraction < 0.5 else whole + 1
        hour = ((value - day_number) + 0.5) * 24.0
        return cls(day_number, hour)

    @property
    def value(self) -> float:
        return (float(self.day_number) - 0.5) + self.hour / 24.0

    @property
    def parts(self) -> tuple[float, float]:
        return float(self.day_number) - 0.5, self.hour / 24.0

    @property
    def day_of_week(self) -> int:
        return self.day_number % 7

    def adding_seconds(self, seconds: float) -> "JulianDate":
        if not math.isfinite(seconds):
            raise CalendarError("time offset must be finite")
        hours = self.hour + seconds / 3600.0
        if not math.isfinite(hours) or abs(hours) > 24.0 * 732_000_000:
            raise CalendarError("time offset exceeds supported calendar range")
        carry = math.floor(hours / 24.0)
        remainder = hours - float(carry) * 24.0
        if remainder >= 24.0:
            carry += 1
            remainder = 0.0
        return JulianDate(self.day_number + carry, remainder)

    def to_calendar(self, calendar: CalendarSystem | str = CalendarSystem.GREGORIAN) -> CalendarDate:
        calendar = _system(calendar)
        if not _year_start(-1_000_000, calendar) <= self.day_number < _year_start(1_000_001, calendar):
            raise CalendarError("Julian date lies outside years -1000000...1000000")
        low, high = -1_000_000, 1_000_001
        while high - low > 1:
            middle = (low + high) // 2
            if _year_start(middle, calendar) <= self.day_number:
                low = middle
            else:
                high = middle
        remaining = self.day_number - _year_start(low, calendar)
        month = 1
        while remaining >= _month_days(low, month, calendar):
            remaining -= _month_days(low, month, calendar)
            month += 1
        return CalendarDate(low, month, remaining + 1, self.hour, calendar)

    def decimal_year(self) -> float:
        date = self.to_calendar()
        elapsed = float(self.day_number - _year_start(date.year, CalendarSystem.GREGORIAN)) + self.hour / 24.0
        length = _year_start(date.year + 1, CalendarSystem.GREGORIAN) - _year_start(date.year, CalendarSystem.GREGORIAN)
        return float(date.year) + elapsed / float(length)
