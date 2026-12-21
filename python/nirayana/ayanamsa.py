# SPDX-License-Identifier: MIT
"""Explicit epoch anchors propagated by IAU 2006 general precession."""
from dataclasses import dataclass
import math
from .calendar import JulianDate
from .time import Instant


class PositionError(ValueError):
    """An invalid position convention or undefined direction."""


@dataclass(frozen=True)
class Ayanamsa:
    name: str
    epoch_jd: JulianDate | float | None = None
    epoch_degrees: float | None = None
    include_nutation: bool = False
    anchor_mode: str = 'explicit'

    def __post_init__(self):
        if self.name not in ('tropical', 'lahiri', 'krishnamurti', 'raman', 'fagan_bradley', 'yukteshwar'):
            raise PositionError(f'unknown ayanamsa {self.name!r}')
        if not isinstance(self.include_nutation, bool):
            raise PositionError('include_nutation must be boolean')
        if self.anchor_mode not in ('explicit', 'reference_j2000'):
            raise PositionError('anchor_mode must be explicit or reference_j2000')
        if self.anchor_mode == 'reference_j2000':
            if self.name == 'tropical' or self.epoch_jd is not None or self.epoch_degrees is not None:
                raise PositionError('reference_j2000 requires a non-tropical name and no explicit anchor')
            # Exact maintainer-supplied fits; see docs/AYANAMSA-ANCHORS.md.
            anchors = {'lahiri': 23.8570923254552, 'krishnamurti': 23.760240012072813,
                       'raman': 22.41079101207282, 'fagan_bradley': 24.740299966181283,
                       'yukteshwar': 22.47880299955449}
            object.__setattr__(self, 'epoch_jd', JulianDate.from_value(2451545.0))
            object.__setattr__(self, 'epoch_degrees', anchors[self.name])
        if self.name == 'tropical':
            if self.epoch_jd is not None or self.epoch_degrees is not None or self.include_nutation:
                raise PositionError('tropical is exactly zero and accepts no anchor or nutation')
        else:
            if self.epoch_jd is None or self.epoch_degrees is None:
                raise PositionError(f'{self.name} requires explicit epoch_jd (TT) and mean epoch_degrees; historical anchor is open')
            if isinstance(self.epoch_degrees, bool) or not isinstance(self.epoch_degrees, (int, float)) or not math.isfinite(self.epoch_degrees):
                raise PositionError('epoch_degrees must be finite')
            if not isinstance(self.epoch_jd, JulianDate):
                object.__setattr__(self, 'epoch_jd', JulianDate.from_value(self.epoch_jd))

    @property
    def provenance(self) -> str:
        if self.anchor_mode == 'reference_j2000':
            return 'fitted to a reference implementation at J2000, not published'
        return 'zero by definition' if self.name == 'tropical' else 'caller-supplied explicit anchor'

    def degrees(self, instant: Instant) -> float:
        if self.name == 'tropical':
            return 0.0
        import erfa
        first, second = instant.tt.parts
        before = float(erfa.p06e(*self.epoch_jd.parts)[12])
        after = float(erfa.p06e(first, second)[12])
        value = self.epoch_degrees + (after - before) * (180.0 / math.pi)
        if self.include_nutation:
            value += float(erfa.nut06a(first, second)[0]) * (180.0 / math.pi)
        return value % 360.0


@dataclass(frozen=True)
class Sidereal:
    ayanamsa: Ayanamsa
    convention: str = 'mean_equinox'

    def __post_init__(self):
        if not isinstance(self.ayanamsa, Ayanamsa):
            raise PositionError('Sidereal requires an explicit Ayanamsa definition')
        if self.convention not in ('mean_equinox', 'apparent'):
            raise PositionError('sidereal convention must be mean_equinox or apparent')

    @property
    def uses_mean_equinox(self):
        return self.ayanamsa.name != 'tropical' and self.convention == 'mean_equinox'

    def degrees(self, instant):
        return self.ayanamsa.degrees(instant)
