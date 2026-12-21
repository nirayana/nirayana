# SPDX-License-Identifier: MIT
"""IAU sidereal time and explicitly oriented horizon/ecliptic intersections."""
from dataclasses import dataclass
import math
from .time import Instant
from .positions import zodiac_definition


class AngleError(ValueError):
    """Invalid chart-orientation inputs."""


class PolarLocationError(AngleError):
    """The geographic poles do not define a unique chart orientation."""


class UndefinedAscendantError(AngleError):
    """No numerically determinate, strictly rising ecliptic point exists."""


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise AngleError(f'{name} must be finite')
    return float(value)


def _instant(instant):
    if not isinstance(instant, Instant):
        raise AngleError('an Instant with explicit UT1/TT convention is required')


def _context(instant):
    import erfa
    _instant(instant)
    first, second = instant.tt.parts
    gamma, phi, psi, epsilon = map(float, erfa.pfw06(first, second))
    dpsi, deps = map(float, erfa.nut06a(first, second))
    matrix = erfa.fw2m(gamma, phi, psi+dpsi, epsilon+deps)
    gast = float(erfa.gst06(*instant.ut.parts, first, second, matrix))
    return gast, epsilon+deps, dpsi


def sidereal_time(instant, *, kind='apparent', longitude=0.0):
    """Return local IAU 2006/2000A sidereal hours in [0,24), east positive."""
    _instant(instant)
    longitude = _number(longitude, 'longitude') % 360.0
    if kind == 'mean':
        import erfa
        angle = float(erfa.gmst06(*instant.ut.parts, *instant.tt.parts))
    elif kind == 'apparent':
        angle = _context(instant)[0]
    else:
        raise AngleError('kind must be mean or apparent')
    return (angle * (12.0/math.pi) + longitude/15.0) % 24.0


@dataclass(frozen=True)
class Angles:
    ascendant: float
    mc: float
    armc: float
    whole_sign_cusps: tuple[float, ...]


def _location(latitude, longitude):
    latitude = _number(latitude, 'latitude')
    longitude = _number(longitude, 'longitude') % 360.0
    if abs(latitude) > 90:
        raise AngleError('latitude must be in [-90,90] degrees')
    if abs(latitude) == 90:
        raise PolarLocationError('angles are undefined at latitude +90 or -90 degrees')
    radians = latitude * (math.pi/180.0)
    return math.sin(radians), math.cos(radians), longitude


def _geometry(theta, epsilon, sine_phi, cosine_phi):
    sine, cosine = math.sin(theta), math.cos(theta)
    tilt, flat = math.sin(epsilon), math.cos(epsilon)
    x = -(flat*cosine_phi*sine + tilt*sine_phi)
    y = cosine_phi*cosine
    length = math.sqrt(x*x + y*y)
    east = -x*sine + y*flat*cosine
    tolerance = 64.0 * 2.0**-52
    if length <= tolerance or abs(east) <= tolerance*length:
        raise UndefinedAscendantError('ecliptic/horizon coincidence or tangency has no unique rising point')
    if east < 0:
        x, y = -x, -y
    degrees = 180.0/math.pi
    return (math.atan2(y, x)*degrees) % 360.0, (math.atan2(sine, flat*cosine)*degrees) % 360.0


def _angles(instant, location, definition):
    _instant(instant)
    gast, epsilon, dpsi = _context(instant)
    sine_phi, cosine_phi, longitude = location
    hours = (gast * (12.0/math.pi) + longitude/15.0) % 24.0
    armc = hours * 15.0
    ascendant, mc = _geometry(armc*(math.pi/180.0), epsilon, sine_phi, cosine_phi)
    offset = definition.degrees(instant)
    if definition.uses_mean_equinox:
        offset += dpsi * (180.0/math.pi)
    ascendant, mc = (ascendant-offset) % 360.0, (mc-offset) % 360.0
    first = 30.0 * math.floor(ascendant/30.0)
    cusps = tuple((first + 30.0*index) % 360.0 for index in range(12))
    return Angles(ascendant, mc, armc, cusps)


def angles(instant, *, latitude, longitude, zodiac=None):
    return _angles(instant, _location(latitude, longitude), zodiac_definition(zodiac))


def angle_series(instants, *, latitude, longitude, zodiac=None):
    """Ordered chart orientations with common location and zodiac; no frame approximation."""
    location, definition = _location(latitude, longitude), zodiac_definition(zodiac)
    return [_angles(instant, location, definition) for instant in instants]


@dataclass(frozen=True)
class EarthOrientation:
    """IAU 2006/2000A quantities at TT, in degrees, requiring no kernel."""
    mean_obliquity: float
    true_obliquity: float
    nutation_longitude: float
    nutation_obliquity: float


def earth_orientation(instant):
    """Return mean/true obliquity and nutation in longitude/obliquity."""
    import erfa
    _instant(instant)
    _, _, _, epsilon = map(float, erfa.pfw06(*instant.tt.parts))
    longitude, obliquity = map(float, erfa.nut06a(*instant.tt.parts))
    degrees=180.0/math.pi
    return EarthOrientation(epsilon*degrees,(epsilon+obliquity)*degrees,
                            longitude*degrees,obliquity*degrees)
