# SPDX-License-Identifier: MIT
"""Immutable geometric and apparent ephemeris."""
from dataclasses import dataclass
from pathlib import Path

from .spk import SPK, SPKError, StateVector
from .time import Instant
from .coverage import KernelCoverage


@dataclass(frozen=True, slots=True, init=False)
class Ephemeris:
    kernel: SPK
    coverage: KernelCoverage

    def __init__(self, path: str | Path):
        if hasattr(self, "kernel"):
            raise SPKError("an Ephemeris is immutable; open a new instance")
        object.__setattr__(self, "kernel", SPK(path))
        object.__setattr__(self, "coverage", KernelCoverage.from_segments(self.kernel.segments))

    def state(self, target: int, center: int = 0, *, at: Instant) -> StateVector:
        """Return J2000 Cartesian km and km/s at the instant's TDB date."""
        self.coverage.require(at)
        date = at.tdb
        seconds = ((float(date.day_number) - 2451545.0) - 0.5) * 86400.0 + date.hour * 3600.0
        return self.kernel.state(target, center, seconds)


    def position(self, body: str, at: Instant, *, zodiac=None, **options):
        """Return apparent spherical coordinates and daily rates; see POSITIONS.md."""
        from .positions import position
        return position(self, body, at, zodiac=zodiac, **options)

    def positions(self, bodies, at: Instant, *, zodiac=None, **options):
        """Evaluate ordered bodies using shared immutable per-instant contexts."""
        from .positions import positions
        return positions(self, bodies, at, zodiac=zodiac, **options)

    def position_series(self, body: str, instants, *, zodiac=None, **options):
        """Evaluate one body at ordered instants with common conventions."""
        from .positions import position_series
        return position_series(self, body, instants, zodiac=zodiac, **options)

    def ayanamsa(self, name: str, at: Instant, *, epoch_jd=None, epoch_degrees=None, include_nutation=False,
                 anchor_mode='explicit'):
        from .ayanamsa import Ayanamsa
        return Ayanamsa(name, epoch_jd, epoch_degrees, include_nutation, anchor_mode).degrees(at)

    def sidereal_time(self, at: Instant, *, kind='apparent', longitude=0.0):
        from .angles import sidereal_time
        return sidereal_time(at, kind=kind, longitude=longitude)

    def angles(self, at: Instant, *, latitude, longitude, zodiac=None):
        from .angles import angles
        return angles(at, latitude=latitude, longitude=longitude, zodiac=zodiac)

    def angle_series(self, instants, *, latitude, longitude, zodiac=None):
        from .angles import angle_series
        return angle_series(instants, latitude=latitude, longitude=longitude, zodiac=zodiac)

    def event_altitude(self, body, at, observer, options=None):
        from .events import event_altitude
        return event_altitude(self, body, at, observer, options)

    def next_rise(self, body, after, observer, *, window_days=1.0, options=None, delta_t=None):
        from .events import search_events
        return search_events(self,body,after,observer,window_days,options,delta_t)[0]

    def next_set(self, body, after, observer, *, window_days=1.0, options=None, delta_t=None):
        from .events import search_events
        return search_events(self,body,after,observer,window_days,options,delta_t)[1]

    def rise_set_series(self, body, start, days, observer, *, options=None, delta_t=None):
        from .events import rise_set_series
        return rise_set_series(self,body,start,days,observer,options,delta_t)

    def eclipses(self, start, end, *, body=None, options=None, delta_t=None):
        from .eclipses import eclipses
        return eclipses(self,start,end,body=body,options=options,delta_t=delta_t)

    def next_solar_eclipse(self, after, **options):
        from .eclipses import next_eclipse
        return next_eclipse(self,after,'solar',**options)

    def next_lunar_eclipse(self, after, **options):
        from .eclipses import next_eclipse
        return next_eclipse(self,after,'lunar',**options)
