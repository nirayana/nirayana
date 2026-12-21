# SPDX-License-Identifier: MIT
"""DE440 apparent directions using explicit ERFA correction conventions."""
from dataclasses import dataclass
import math
from .ayanamsa import Ayanamsa, PositionError, Sidereal
from .time import ConstantDeltaT, Instant

AU_KM = 149597870.7
LIGHT_KM_S = 299792.458
DEGREES = 180.0 / math.pi


def dot(a, b):
    return (a[0]*b[0] + a[1]*b[1]) + a[2]*b[2]


def norm(a):
    return math.sqrt(dot(a, a))


def unit(a):
    length = norm(a)
    if not math.isfinite(length) or length == 0:
        raise PositionError('direction is undefined for zero or non-finite range')
    return tuple(value / length for value in a)


def subtract(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def multiply(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def transpose(matrix):
    return tuple(tuple(matrix[j][i] for j in range(3)) for i in range(3))


def orientation(instant, true_equinox, ecliptic, enabled=True):
    import erfa
    if enabled:
        first, second = instant.tt.parts
        gamma, phi, psi, epsilon = map(float, erfa.pfw06(first, second))
        dpsi, deps = map(float, erfa.nut06a(first, second)) if true_equinox else (0.0, 0.0)
        matrix = tuple(tuple(map(float, row)) for row in erfa.fw2m(gamma, phi, psi+dpsi, epsilon+deps))
        epsilon += deps
    else:
        matrix = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        epsilon = float(erfa.obl06(2451545.0, 0.0))
    if ecliptic:
        cosine, sine = math.cos(epsilon), math.sin(epsilon)
        matrix = (matrix[0], tuple(cosine*matrix[1][i] + sine*matrix[2][i] for i in range(3)),
                  tuple(-sine*matrix[1][i] + cosine*matrix[2][i] for i in range(3)))
    return matrix


@dataclass(frozen=True)
class PositionOptions:
    origin: str = 'geocentric'
    frame: str = 'ecliptic'
    equinox: str = 'true_of_date'
    light_time: bool = True
    solar_deflection: bool = True
    aberration: bool = True
    precession_nutation: bool = True
    planet_reference: str = 'barycenter'
    light_time_tolerance_seconds: float = 1e-7
    light_time_max_iterations: int = 12
    deflection_limiter: float = 1e-6
    speed_step_seconds: float = 60.0

    def __post_init__(self):
        for field, choices in (('origin', ('geocentric', 'heliocentric')), ('frame', ('ecliptic', 'equatorial')),
                               ('equinox', ('true_of_date', 'mean_of_date')), ('planet_reference', ('center', 'barycenter'))):
            if getattr(self, field) not in choices:
                raise PositionError(f'{field} must be one of {choices}')
        for field in ('light_time', 'solar_deflection', 'aberration', 'precession_nutation'):
            if not isinstance(getattr(self, field), bool):
                raise PositionError(f'{field} must be boolean')
        for field in ('light_time_tolerance_seconds', 'deflection_limiter', 'speed_step_seconds'):
            value = getattr(self, field)
            if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
                raise PositionError(f'{field} must be finite and positive')
        if type(self.light_time_max_iterations) is not int or self.light_time_max_iterations < 1:
            raise PositionError('light_time_max_iterations must be a positive integer')
        if not 0.001 <= self.speed_step_seconds <= 3600:
            raise PositionError('speed_step_seconds must be from 0.001 through 3600')


@dataclass(frozen=True)
class Position:
    longitude: float
    latitude: float
    distance: float
    longitude_speed: float
    latitude_speed: float
    distance_speed: float


def zodiac_definition(zodiac):
    if zodiac is None:
        return Sidereal(Ayanamsa('tropical'))
    if isinstance(zodiac, Sidereal):
        return zodiac
    if isinstance(zodiac, Ayanamsa):
        return Sidereal(zodiac)
    if isinstance(zodiac, dict):
        if zodiac == {'kind': 'tropical'}:
            return Sidereal(Ayanamsa('tropical'))
        if zodiac.get('kind') == 'sidereal':
            allowed = {'kind', 'ayanamsa', 'epoch_jd', 'epoch_degrees', 'include_nutation', 'anchor_mode', 'convention'}
            if set(zodiac) - allowed:
                raise PositionError('unknown sidereal zodiac option')
            epoch = zodiac.get('epoch_jd')
            if isinstance(epoch, dict):
                from .calendar import JulianDate
                epoch = JulianDate(**epoch)
            return Sidereal(Ayanamsa(zodiac.get('ayanamsa'), epoch, zodiac.get('epoch_degrees'),
                           zodiac.get('include_nutation', False), zodiac.get('anchor_mode', 'explicit')),
                           zodiac.get('convention', 'mean_equinox'))
    raise PositionError('zodiac must be tropical or an explicit Sidereal definition')


def target_id(body, reference):
    names = ('mercury', 'venus', 'earth', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto')
    if body == 'sun':
        return 10
    if body == 'moon':
        return 301
    if body in names and body != 'earth':
        identifier = names.index(body) + 1
        return identifier if reference == 'barycenter' else identifier * 100 + 99
    raise PositionError(f'unsupported body {body!r}')


def tdb_seconds(instant):
    date = instant.tdb
    return ((float(date.day_number) - 2451545.0) - 0.5) * 86400.0 + date.hour * 3600.0


@dataclass(frozen=True)
class SampleContext:
    instant: Instant
    time: float
    matrix: tuple
    mean: tuple | None
    observer: object
    sun: object
    solar: tuple | None
    solar_distance: float
    velocity: tuple | None
    factor: float
    offset: float


def sample_context(ephemeris, bodies, instant, options, definition, observer_offset=None, output_matrix=None):
    ephemeris.coverage.require(instant)
    time = tdb_seconds(instant)
    matrix = output_matrix if output_matrix is not None else orientation(instant, options.equinox == 'true_of_date' and not definition.uses_mean_equinox,
                         options.frame == 'ecliptic', options.precession_nutation)
    mean = orientation(instant, False, True) if any(body in ('mean_node', 'true_node') for body in bodies) else None
    center = 399 if options.origin == 'geocentric' else 10
    material = any(body not in ('mean_node', 'true_node') and target_id(body, options.planet_reference) != center for body in bodies)
    observer = ephemeris.kernel.state(center, 0, time) if material else None
    if observer is not None and observer_offset is not None:
        observer = observer + observer_offset
    sun = solar = velocity = None
    solar_distance, factor = 0.0, 1.0
    if material and (options.solar_deflection or options.aberration):
        sun = observer if center == 10 else ephemeris.kernel.state(10, 0, time)
        solar = subtract(observer.position, sun.position)
        solar_distance = norm(solar) / AU_KM
        if options.aberration:
            velocity = tuple(value / LIGHT_KM_S for value in observer.velocity)
            factor = math.sqrt(1.0-dot(velocity, velocity))
    return SampleContext(instant, time, matrix, mean, observer, sun, solar,
                         solar_distance, velocity, factor, definition.degrees(instant))


def direction(ephemeris, body, context, options):
    import erfa
    instant, time, matrix = context.instant, context.time, context.matrix
    if body in ('mean_node', 'true_node'):
        if options.origin != 'geocentric':
            raise PositionError('lunar nodes require geocentric origin')
        mean = context.mean
        if body == 'mean_node':
            first, second = instant.tt.parts
            angle = float(erfa.faom03(((first - 2451545.0) + second) / 36525.0))
            node = (math.cos(angle), math.sin(angle), 0.0)
        else:
            state = ephemeris.kernel.state(301, 399, time)
            r, v = multiply(mean, state.position), multiply(mean, state.velocity)
            hx = r[1]*v[2] - r[2]*v[1]
            hy = r[2]*v[0] - r[0]*v[2]
            node = unit((-hy, hx, 0.0))
        vector = multiply(matrix, multiply(transpose(mean), node))
        distance = 0.0
    else:
        target = target_id(body, options.planet_reference)
        center = 399 if options.origin == 'geocentric' else 10
        if target == center:
            return ((-context.offset) % 360.0, 0.0, 0.0)
        observer = context.observer
        delay = 0.0
        if options.light_time:
            for _ in range(options.light_time_max_iterations):
                state = ephemeris.kernel.state(target, 0, time-delay)
                next_delay = norm(subtract(state.position, observer.position)) / LIGHT_KM_S
                converged = abs(next_delay - delay) <= options.light_time_tolerance_seconds
                delay = next_delay
                if converged:
                    break
            else:
                raise PositionError('light-time iteration did not converge; increase iteration limit')
        state = ephemeris.kernel.state(target, 0, time-delay)
        relative = subtract(state.position, observer.position)
        distance = norm(relative) / AU_KM
        vector = unit(relative)
        if options.solar_deflection or options.aberration:
            sun, solar, solar_distance = context.sun, context.solar, context.solar_distance
            if options.solar_deflection and body != 'sun' and center != 10:
                vector = tuple(map(float, erfa.ld(1.0, vector, unit(subtract(state.position, sun.position)),
                    unit(solar), solar_distance, options.deflection_limiter / (solar_distance * solar_distance))))
                vector = unit(vector)
            if options.aberration:
                velocity, factor = context.velocity, context.factor
                vector = tuple(map(float, erfa.ab(vector, velocity, solar_distance if center != 10 else math.inf, factor)))
        vector = multiply(matrix, vector)
    longitude = (math.atan2(vector[1], vector[0]) * DEGREES) % 360.0
    latitude = math.atan2(vector[2], math.sqrt(vector[0]*vector[0] + vector[1]*vector[1])) * DEGREES
    if body in ('mean_node', 'true_node') and options.frame == 'ecliptic' and options.precession_nutation:
        latitude = 0.0
    longitude = (longitude - context.offset) % 360.0
    return longitude, latitude, distance


def validate_bodies(bodies, options):
    for body in bodies:
        if body in ('mean_node', 'true_node'):
            if options.origin != 'geocentric':
                raise PositionError('lunar nodes require geocentric origin')
        else:
            target_id(body, options.planet_reference)


def prepared_positions(ephemeris, bodies, instant, options, definition):
    if not isinstance(instant, Instant):
        raise PositionError('position requires an Instant with explicit UT1/TT convention')
    ephemeris.coverage.require(instant)
    if not bodies:
        return []
    step = options.speed_step_seconds
    model = ConstantDeltaT(instant.delta_t_seconds)
    before = Instant(instant.ut.adding_seconds(-step), model)
    after = Instant(instant.ut.adding_seconds(step), model)
    at, minus, plus = (sample_context(ephemeris, bodies, epoch, options, definition)
                       for epoch in (instant, before, after))
    span = 2.0 * step / 86400.0
    results = []
    for body in bodies:
        value = direction(ephemeris, body, at, options)
        left = direction(ephemeris, body, minus, options)
        right = direction(ephemeris, body, plus, options)
        speed = (((right[0]-left[0]+180.0) % 360.0)-180.0) / span
        results.append(Position(*value, speed, (right[1]-left[1])/span, (right[2]-left[2])/span))
    return results


def positions(ephemeris, bodies, instant, *, zodiac=None, **kwargs):
    options = PositionOptions(**kwargs)
    definition = zodiac_definition(zodiac)
    bodies = tuple(bodies)
    validate_bodies(bodies, options)
    return prepared_positions(ephemeris, bodies, instant, options, definition)


def position_series(ephemeris, body, instants, *, zodiac=None, **kwargs):
    options = PositionOptions(**kwargs)
    definition = zodiac_definition(zodiac)
    validate_bodies((body,), options)
    return [prepared_positions(ephemeris, (body,), instant, options, definition)[0] for instant in instants]


def position(ephemeris, body, instant, *, zodiac=None, **kwargs):
    return positions(ephemeris, (body,), instant, zodiac=zodiac, **kwargs)[0]
