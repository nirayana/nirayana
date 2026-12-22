# SPDX-License-Identifier: MIT
"""Immutable UT1, TT and geocentric TDB time conversion."""
from dataclasses import dataclass
from enum import Enum
import math
from typing import Protocol

from .calendar import CalendarDate, CalendarSystem, JulianDate
from ._deltat_data import OBSERVED, SPLINE


class TimeError(ValueError):
    """An invalid time model or unsupported time conversion."""


class DeltaTModel(Protocol):
    def seconds(self, ut: JulianDate) -> float:
        """Return TT minus UT1 in seconds."""
        ...


@dataclass(frozen=True)
class ConstantDeltaT:
    value: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.value):
            raise TimeError("constant Delta T must be finite seconds")

    def seconds(self, ut: JulianDate) -> float:
        return self.value


class ExtrapolationJoin(str, Enum):
    MATCH_VALUE_AND_RATE = "match_value_and_rate"
    MATCH_ENDPOINT = "match_endpoint"
    PUBLISHED_UNSHIFTED = "published_unshifted"


class DeltaTRegime(str, Enum):
    ANCIENT_EXTRAPOLATION = "ancient_extrapolation"
    HISTORICAL_SPLINE = "historical_spline"
    OBSERVED = "observed"
    FUTURE_EXTRAPOLATION = "future_extrapolation"


def _parabola(year: float) -> float:
    centuries = (year - 1825.0) / 100.0
    return -320.0 + (32.5 * centuries) * centuries


def _parabola_rate(year: float) -> float:
    return (2.0 * 32.5) * (year - 1825.0) / 10000.0


def _remaining_gap(gap: float, gap_rate: float, elapsed: float) -> float:
    """Gap to the parabola after `elapsed` years; matches value and rate at zero, then closes.

    The unusual part of the rate fades over 20 years and the rest over 1000; see docs/TIME.md.
    """
    fading = (gap_rate + gap / 1000.0) / (1.0 / 1000.0 - 1.0 / 20.0)
    return (gap - fading) * math.exp(-elapsed / 1000.0) + fading * math.exp(-elapsed / 20.0)


@dataclass(frozen=True)
class DefaultDeltaT:
    """Addendum 2020 spline, USNO observations, 2016 parabolic extrapolation.

    The future value-and-rate join and the endpoint offsets are project
    conventions; see docs/TIME.md.
    Observed input is a fixed snapshot, not a service that updates at runtime.
    """
    extrapolation_join: ExtrapolationJoin = ExtrapolationJoin.MATCH_VALUE_AND_RATE
    observation_start: JulianDate | None = None

    def __post_init__(self) -> None:
        try:
            object.__setattr__(self, "extrapolation_join", ExtrapolationJoin(self.extrapolation_join))
        except (ValueError, TypeError) as exc:
            raise TimeError(
                "extrapolation join must be match_value_and_rate, match_endpoint, or published_unshifted"
            ) from exc
        first = JulianDate(OBSERVED[0][0])
        start = first if self.observation_start is None else self.observation_start
        end = CalendarDate(2019, 1, 1).to_julian_date()
        if not isinstance(start, JulianDate) or not (first.day_number, first.hour) <= (start.day_number, start.hour) <= (end.day_number, end.hour):
            raise TimeError("observation handoff must be from 1973-02-01 through 2019-01-01")
        object.__setattr__(self, "observation_start", start)

    def regime(self, ut: JulianDate) -> DeltaTRegime:
        year = ut.decimal_year()
        if year < -720.0:
            return DeltaTRegime.ANCIENT_EXTRAPOLATION
        if (ut.day_number, ut.hour) < (self.observation_start.day_number, self.observation_start.hour):
            return DeltaTRegime.HISTORICAL_SPLINE
        last_day = OBSERVED[-1][0]
        if ut.day_number < last_day or (ut.day_number == last_day and ut.hour == 0.0):
            return DeltaTRegime.OBSERVED
        return DeltaTRegime.FUTURE_EXTRAPOLATION

    def seconds(self, ut: JulianDate) -> float:
        year = ut.decimal_year()
        regime = self.regime(ut)
        if regime == DeltaTRegime.ANCIENT_EXTRAPOLATION:
            value = _parabola(year)
            if self.extrapolation_join != ExtrapolationJoin.PUBLISHED_UNSHIFTED:
                value = value + (SPLINE[0][2] - _parabola(SPLINE[0][0]))
            return value
        if regime == DeltaTRegime.HISTORICAL_SPLINE:
            low, high = 0, len(SPLINE)
            while high - low > 1:
                middle = (low + high) // 2
                if SPLINE[middle][0] <= year:
                    low = middle
                else:
                    high = middle
            begin, end, a0, a1, a2, a3 = SPLINE[low]
            t = (year - begin) / (end - begin)
            return ((a3 * t + a2) * t + a1) * t + a0
        if regime == DeltaTRegime.OBSERVED:
            low, high = 0, len(OBSERVED)
            while high - low > 1:
                middle = (low + high) // 2
                if OBSERVED[middle][0] <= ut.day_number:
                    low = middle
                else:
                    high = middle
            day, value = OBSERVED[low]
            if low == len(OBSERVED) - 1:
                return value
            next_day, next_value = OBSERVED[low + 1]
            elapsed = float(ut.day_number - day) + ut.hour / 24.0
            fraction = elapsed / float(next_day - day)
            return value + fraction * (next_value - value)
        value = _parabola(year)
        if self.extrapolation_join == ExtrapolationJoin.MATCH_ENDPOINT:
            last_day, last_value = OBSERVED[-1]
            last_year = JulianDate(last_day).decimal_year()
            value = value + (last_value - _parabola(last_year))
        elif self.extrapolation_join == ExtrapolationJoin.MATCH_VALUE_AND_RATE:
            last_day, last_value = OBSERVED[-1]
            prior_day, prior_value = OBSERVED[-13]
            last_year = JulianDate(last_day).decimal_year()
            prior_year = JulianDate(prior_day).decimal_year()
            rate = (last_value - prior_value) / (last_year - prior_year)
            gap = last_value - _parabola(last_year)
            gap_rate = rate - _parabola_rate(last_year)
            value = value + _remaining_gap(gap, gap_rate, year - last_year)
        return value


@dataclass(frozen=True, init=False)
class Instant:
    ut: JulianDate
    tt: JulianDate
    tdb: JulianDate
    delta_t_seconds: float
    tdb_minus_tt_seconds: float

    def __init__(self, ut: JulianDate | float, delta_t: DeltaTModel | None = None) -> None:
        if hasattr(self, "ut"):
            raise TimeError("an Instant is immutable; create a new instance")
        import erfa
        if erfa.version.erfa_version != "2.0.1":
            raise TimeError("time conversion requires ERFA 2.0.1; install the pinned pyerfa dependency")
        ut = ut if isinstance(ut, JulianDate) else JulianDate.from_value(ut)
        model = DefaultDeltaT() if delta_t is None else delta_t
        seconds = float(model.seconds(ut))
        if not math.isfinite(seconds):
            raise TimeError("Delta T model returned non-finite seconds")
        tt = ut.adding_seconds(seconds)
        first, second = tt.parts
        offset = float(erfa.dtdb(first, second, ut.hour / 24.0, 0.0, 0.0, 0.0))
        if not math.isfinite(offset):
            raise TimeError("ERFA returned a non-finite TDB-TT offset")
        object.__setattr__(self, "ut", ut)
        object.__setattr__(self, "tt", tt)
        object.__setattr__(self, "tdb", tt.adding_seconds(offset))
        object.__setattr__(self, "delta_t_seconds", seconds)
        object.__setattr__(self, "tdb_minus_tt_seconds", offset)

    def earth_orientation(self):
        """IAU 2006/2000A mean/true obliquity and nutation, in degrees at TT."""
        from .angles import earth_orientation
        return earth_orientation(self)

    def sidereal_time(self, *, kind='apparent', longitude=0.0):
        from .angles import sidereal_time
        return sidereal_time(self, kind=kind, longitude=longitude)

    def angles(self, *, latitude, longitude, zodiac=None):
        from .angles import angles
        return angles(self, latitude=latitude, longitude=longitude, zodiac=zodiac)

    @classmethod
    def from_calendar(cls, year: int, month: int, day: int, hour: float = 0.0,
                      calendar: CalendarSystem | str = CalendarSystem.GREGORIAN,
                      delta_t: DeltaTModel | None = None) -> "Instant":
        return cls(CalendarDate(year, month, day, hour, calendar).to_julian_date(), delta_t)

    @classmethod
    def from_tt(cls, tt: JulianDate | float, delta_t: DeltaTModel | None = None) -> "Instant":
        """Invert the UT1 model while preserving the supplied split TT exactly."""
        import erfa
        tt = tt if isinstance(tt,JulianDate) else JulianDate.from_value(tt)
        model = DefaultDeltaT() if delta_t is None else delta_t
        ut = tt
        for _ in range(12):
            seconds = float(model.seconds(ut))
            revised = tt.adding_seconds(-seconds)
            error = (revised.day_number-ut.day_number)*86400.0+(revised.hour-ut.hour)*3600.0
            ut = revised
            if abs(error) <= 1e-6:
                value = cls(ut,model)
                offset = float(erfa.dtdb(*tt.parts,ut.hour/24.0,0.0,0.0,0.0))
                object.__setattr__(value,'tt',tt)
                object.__setattr__(value,'tdb',tt.adding_seconds(offset))
                object.__setattr__(value,'tdb_minus_tt_seconds',offset)
                return value
        raise TimeError('TT to UT1 inversion did not converge within 12 iterations')
