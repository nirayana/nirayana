# SPDX-License-Identifier: MIT
"""Explicit closed TDB support intervals; no ephemeris fallback."""
from dataclasses import dataclass
from .calendar import CalendarError, JulianDate
from .spk import SPKCoverageError, InvalidSPKError


def tdb_seconds(instant):
    return ((float(instant.tdb.day_number)-2451545.0)-0.5)*86400.0 + instant.tdb.hour*3600.0


def date_label(seconds):
    try:
        jd = JulianDate.from_value(2451545.0 + seconds/86400.0)
        date = jd.to_calendar()
    except CalendarError:
        return f'{seconds} TDB seconds'
    return f'{date.year:04d}-{date.month:02d}-{date.day:02d} {date.hour:012.9f}h TDB (JD {jd.value:.9f})'


@dataclass(frozen=True)
class KernelCoverage:
    intervals: tuple[tuple[float, float], ...]

    @classmethod
    def full_de440(cls):
        return cls(((-14200747200.0, 20514081600.0),))

    @classmethod
    def from_segments(cls, segments):
        groups = {}
        for segment in segments:
            groups.setdefault(segment.target, []).append((segment.start_seconds, segment.end_seconds))
        common = None
        for intervals in groups.values():
            union = []
            for low, high in sorted(intervals):
                if union and low <= union[-1][1]:
                    union[-1] = (union[-1][0], max(high, union[-1][1]))
                else:
                    union.append((low, high))
            common = union if common is None else [(max(a,c),min(b,d)) for a,b in common for c,d in union if max(a,c) <= min(b,d)]
        if not common:
            raise InvalidSPKError('kernel has no common coverage across its targets')
        return cls(tuple(common))

    @property
    def description(self):
        return '; '.join(f'{date_label(a)} through {date_label(b)}' for a,b in self.intervals)

    def require(self, instant, end=None):
        first = tdb_seconds(instant)
        last = first if end is None else tdb_seconds(end)
        if not any(a <= first <= last <= b for a,b in self.intervals):
            raise SPKCoverageError(f'request outside kernel coverage; supported range: {self.description}; no analytic fallback')
