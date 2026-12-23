// SPDX-License-Identifier: MIT
// DE440 apparent directions using explicit ERFA correction conventions.
import { TROPICAL, zodiacDefinition, type Sidereal, type Zodiac } from './ayanamsa.js';
import { secondsFromJ2000 } from './calendar.js';
import type { Ephemeris } from './ephemeris.js';
import { ab, ld } from './erfa/astrometry.js';
import { faom03 } from './erfa/fundamentalArguments.js';
import { nut06a } from './erfa/nutation.js';
import { obl06, pfw06 } from './erfa/precession.js';
import { fw2m } from './erfa/rotation.js';
import { PositionError } from './errors.js';
import {
  DEGREES, dot, modulo, multiply, norm, subtract, transpose, wrapDegrees, type Matrix3, type Vector3,
} from './math.js';
import {
  finiteNumber, requireBoolean, requireChoice, requirePlainObject, resolveOptions, type Resolved,
} from './options.js';
import { addStates, type StateVector } from './spk.js';
import { Instant, shifted } from './time.js';

export const AU_KM = 149597870.7;
const LIGHT_KM_S = 299792.458;

const PLANETS = {
  mercury: 1, venus: 2, mars: 4, jupiter: 5, saturn: 6, uranus: 7, neptune: 8, pluto: 9,
} as const;

export type Planet = keyof typeof PLANETS;
export type LunarNode = 'mean_node' | 'true_node';
export type Body = 'sun' | 'moon' | Planet | LunarNode;

export interface PositionOptions {
  /** Default `geocentric`. */
  readonly origin?: 'geocentric' | 'heliocentric' | undefined;
  /** Default `ecliptic`. Equatorial output reports right ascension as longitude. */
  readonly frame?: 'ecliptic' | 'equatorial' | undefined;
  /** Default `true_of_date`. Mean-equinox sidereal output overrides it. */
  readonly equinox?: 'true_of_date' | 'mean_of_date' | undefined;
  /** Default true. */
  readonly lightTime?: boolean | undefined;
  /** Default true. */
  readonly solarDeflection?: boolean | undefined;
  /** Default true. */
  readonly aberration?: boolean | undefined;
  /** Default true. False keeps J2000 axes. */
  readonly precessionNutation?: boolean | undefined;
  /** Default `barycenter`: the planetary system's barycenter. */
  readonly planetReference?: 'center' | 'barycenter' | undefined;
  /** Default 1e-7. */
  readonly lightTimeToleranceSeconds?: number | undefined;
  /** Default 12. */
  readonly lightTimeMaxIterations?: number | undefined;
  /** Default 1e-6. */
  readonly deflectionLimiter?: number | undefined;
  /** Default 60. Half-width of the symmetric difference used for daily rates. */
  readonly speedStepSeconds?: number | undefined;
}

/** Position options plus the output zodiac, tropical by default. */
export interface PositionQuery extends PositionOptions {
  readonly zodiac?: Zodiac | undefined;
}

/** Spherical coordinates in degrees and au, with rates per day. */
export interface Position {
  readonly longitude: number;
  readonly latitude: number;
  readonly distance: number;
  readonly longitudeSpeed: number;
  readonly latitudeSpeed: number;
  readonly distanceSpeed: number;
}

export type ResolvedPositionOptions = Resolved<PositionOptions>;

export const defaultPositionOptions: ResolvedPositionOptions = Object.freeze({
  origin: 'geocentric',
  frame: 'ecliptic',
  equinox: 'true_of_date',
  lightTime: true,
  solarDeflection: true,
  aberration: true,
  precessionNutation: true,
  planetReference: 'barycenter',
  lightTimeToleranceSeconds: 1e-7,
  lightTimeMaxIterations: 12,
  deflectionLimiter: 1e-6,
  speedStepSeconds: 60.0,
});

export function positionOptions(supplied: PositionOptions): ResolvedPositionOptions {
  const options = resolveOptions(defaultPositionOptions, supplied, PositionError);
  requireChoice(options.origin, ['geocentric', 'heliocentric'], 'origin', PositionError);
  requireChoice(options.frame, ['ecliptic', 'equatorial'], 'frame', PositionError);
  requireChoice(options.equinox, ['true_of_date', 'mean_of_date'], 'equinox', PositionError);
  requireChoice(options.planetReference, ['center', 'barycenter'], 'planetReference', PositionError);
  for (const name of ['lightTime', 'solarDeflection', 'aberration', 'precessionNutation'] as const) {
    requireBoolean(options[name], name, PositionError);
  }
  for (const name of ['lightTimeToleranceSeconds', 'deflectionLimiter', 'speedStepSeconds'] as const) {
    if (finiteNumber(options[name], name, PositionError) <= 0) {
      throw new PositionError(`${name} must be finite and positive`);
    }
  }
  if (!Number.isInteger(options.lightTimeMaxIterations) || options.lightTimeMaxIterations < 1) {
    throw new PositionError('lightTimeMaxIterations must be a positive integer');
  }
  if (options.speedStepSeconds < 0.001 || options.speedStepSeconds > 3600) {
    throw new PositionError('speedStepSeconds must be from 0.001 through 3600');
  }
  return options;
}

export function unit(a: Vector3): Vector3 {
  const length = norm(a);
  if (!Number.isFinite(length) || length === 0) {
    throw new PositionError('direction is undefined for zero or non-finite range');
  }
  return [a[0] / length, a[1] / length, a[2] / length];
}

const IDENTITY: Matrix3 = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]];

/** Rotation from J2000 axes to the selected frame of date. */
export function orientation(instant: Instant, trueEquinox: boolean, ecliptic: boolean, enabled = true): Matrix3 {
  let matrix = IDENTITY;
  let epsilon: number;
  if (enabled) {
    const [first, second] = instant.tt.parts;
    const angles = pfw06(first, second);
    const [dpsi, deps] = trueEquinox ? nut06a(first, second) : [0.0, 0.0];
    epsilon = angles.epsilon + deps;
    matrix = fw2m(angles.gamma, angles.phi, angles.psi + dpsi, epsilon);
  } else {
    epsilon = obl06(2451545.0, 0.0);
  }
  if (!ecliptic) return matrix;
  const cosine = Math.cos(epsilon);
  const sine = Math.sin(epsilon);
  const [x, y, z] = matrix;
  return [
    x,
    [cosine * y[0] + sine * z[0], cosine * y[1] + sine * z[1], cosine * y[2] + sine * z[2]],
    [-sine * y[0] + cosine * z[0], -sine * y[1] + cosine * z[1], -sine * y[2] + cosine * z[2]],
  ];
}

function isNode(body: Body): body is LunarNode {
  return body === 'mean_node' || body === 'true_node';
}

function targetId(body: Exclude<Body, LunarNode>, reference: 'center' | 'barycenter'): number {
  if (body === 'sun') return 10;
  if (body === 'moon') return 301;
  if (typeof body !== 'string' || !Object.hasOwn(PLANETS, body)) {
    throw new PositionError(`unsupported body ${String(body)}`);
  }
  const identifier = PLANETS[body];
  return reference === 'barycenter' ? identifier : identifier * 100 + 99;
}

function centerId(options: ResolvedPositionOptions): 10 | 399 {
  return options.origin === 'geocentric' ? 399 : 10;
}

/** The observer's state and, when a correction needs it, the Sun's at the same time. */
interface ObserverContext {
  readonly state: StateVector;
  readonly sun: StateVector;
  /** Observer minus Sun, in km. */
  readonly solar: Vector3;
  readonly solarDistance: number;
  /** Barycentric velocity in units of c. */
  readonly velocity: Vector3;
  readonly factor: number;
}

/** Everything the bodies of one instant share. */
export interface SampleContext {
  readonly instant: Instant;
  readonly time: number;
  readonly matrix: Matrix3;
  readonly mean: Matrix3 | undefined;
  readonly observer: ObserverContext | undefined;
  readonly offset: number;
}

function observerContext(ephemeris: Ephemeris, time: number, options: ResolvedPositionOptions,
                         offset: StateVector | undefined): ObserverContext {
  const center = centerId(options);
  let state = ephemeris.kernel.state(center, 0, time);
  if (offset !== undefined) state = addStates(state, offset);
  let sun = state;
  let solar: Vector3 = [0.0, 0.0, 0.0];
  let velocity: Vector3 = [0.0, 0.0, 0.0];
  let factor = 1.0;
  if (options.solarDeflection || options.aberration) {
    if (center !== 10) sun = ephemeris.kernel.state(10, 0, time);
    solar = subtract(state.position, sun.position);
    if (options.aberration) {
      const [x, y, z] = state.velocity;
      velocity = [x / LIGHT_KM_S, y / LIGHT_KM_S, z / LIGHT_KM_S];
      const squared = dot(velocity, velocity);
      // Math.sqrt would turn an impossible speed into a silent NaN.
      if (!(squared < 1.0)) throw new PositionError('observer velocity must be below the speed of light');
      factor = Math.sqrt(1.0 - squared);
    }
  }
  return { state, sun, solar, solarDistance: norm(solar) / AU_KM, velocity, factor };
}

export function sampleContext(ephemeris: Ephemeris, bodies: readonly Body[], instant: Instant,
                              options: ResolvedPositionOptions, definition: Sidereal = TROPICAL,
                              observerOffset?: StateVector, outputMatrix?: Matrix3): SampleContext {
  ephemeris.coverage.require(instant);
  const time = secondsFromJ2000(instant.tdb);
  const center = centerId(options);
  const material = bodies.some((body) => !isNode(body) && targetId(body, options.planetReference) !== center);
  return {
    instant,
    time,
    matrix: outputMatrix ?? orientation(instant, options.equinox === 'true_of_date' && !definition.usesMeanEquinox,
      options.frame === 'ecliptic', options.precessionNutation),
    mean: bodies.some(isNode) ? orientation(instant, false, true) : undefined,
    observer: material ? observerContext(ephemeris, time, options, observerOffset) : undefined,
    offset: definition.degrees(instant),
  };
}

function nodeDirection(ephemeris: Ephemeris, body: LunarNode, context: SampleContext, mean: Matrix3): Vector3 {
  if (body === 'mean_node') {
    const [first, second] = context.instant.tt.parts;
    const angle = faom03(((first - 2451545.0) + second) / 36525.0);
    return [Math.cos(angle), Math.sin(angle), 0.0];
  }
  // The osculating node lies along the z-axis crossed with the orbital angular momentum.
  const state = ephemeris.kernel.state(301, 399, context.time);
  const r = multiply(mean, state.position);
  const v = multiply(mean, state.velocity);
  const hx = r[1] * v[2] - r[2] * v[1];
  const hy = r[2] * v[0] - r[0] * v[2];
  return unit([-hy, hx, 0.0]);
}

function apparentVector(ephemeris: Ephemeris, target: number, context: SampleContext, observer: ObserverContext,
                        options: ResolvedPositionOptions): { vector: Vector3; distance: number } {
  let delay = 0.0;
  if (options.lightTime) {
    let converged = false;
    for (let iteration = 0; iteration < options.lightTimeMaxIterations && !converged; iteration++) {
      const state = ephemeris.kernel.state(target, 0, context.time - delay);
      const next = norm(subtract(state.position, observer.state.position)) / LIGHT_KM_S;
      converged = Math.abs(next - delay) <= options.lightTimeToleranceSeconds;
      delay = next;
    }
    if (!converged) throw new PositionError('light-time iteration did not converge; increase iteration limit');
  }
  const { position } = ephemeris.kernel.state(target, 0, context.time - delay);
  const relative = subtract(position, observer.state.position);
  let vector = unit(relative);
  const fromEarth = options.origin === 'geocentric';
  const { sun, solar, solarDistance, velocity, factor } = observer;
  if (options.solarDeflection && target !== 10 && fromEarth) {
    vector = unit(ld(1.0, vector, unit(subtract(position, sun.position)), unit(solar), solarDistance,
      options.deflectionLimiter / (solarDistance * solarDistance)));
  }
  if (options.aberration) vector = ab(vector, velocity, fromEarth ? solarDistance : Infinity, factor);
  return { vector, distance: norm(relative) / AU_KM };
}

/** Longitude and latitude in degrees and distance in au at the context's instant. */
export function direction(ephemeris: Ephemeris, body: Body, context: SampleContext,
                          options: ResolvedPositionOptions): Vector3 {
  let vector: Vector3;
  let distance = 0.0;
  if (isNode(body)) {
    if (options.origin !== 'geocentric') throw new PositionError('lunar nodes require geocentric origin');
    const mean = context.mean!;
    vector = multiply(transpose(mean), nodeDirection(ephemeris, body, context, mean));
  } else {
    const target = targetId(body, options.planetReference);
    if (target === centerId(options)) return [wrapDegrees(-context.offset), 0.0, 0.0];
    ({ vector, distance } = apparentVector(ephemeris, target, context, context.observer!, options));
  }
  vector = multiply(context.matrix, vector);
  const longitude = wrapDegrees(Math.atan2(vector[1], vector[0]) * DEGREES);
  let latitude = Math.atan2(vector[2], Math.sqrt(vector[0] * vector[0] + vector[1] * vector[1])) * DEGREES;
  if (isNode(body) && options.frame === 'ecliptic' && options.precessionNutation) latitude = 0.0;
  return [wrapDegrees(longitude - context.offset), latitude, distance];
}

function preparedPositions(ephemeris: Ephemeris, bodies: readonly Body[], instant: Instant,
                           options: ResolvedPositionOptions, definition: Sidereal): Position[] {
  if (!(instant instanceof Instant)) {
    throw new PositionError('position requires an Instant with explicit UT1/TT convention');
  }
  ephemeris.coverage.require(instant);
  if (bodies.length === 0) return [];
  const step = options.speedStepSeconds;
  const [at, before, after] = [instant, shifted(instant, -step), shifted(instant, step)]
    .map((epoch) => sampleContext(ephemeris, bodies, epoch, options, definition)) as
    [SampleContext, SampleContext, SampleContext];
  const span = 2.0 * step / 86400.0;
  return bodies.map((body) => {
    const [longitude, latitude, distance] = direction(ephemeris, body, at, options);
    const left = direction(ephemeris, body, before, options);
    const right = direction(ephemeris, body, after, options);
    return {
      longitude,
      latitude,
      distance,
      longitudeSpeed: (modulo(right[0] - left[0] + 180.0, 360.0) - 180.0) / span,
      latitudeSpeed: (right[1] - left[1]) / span,
      distanceSpeed: (right[2] - left[2]) / span,
    };
  });
}

function prepare(bodies: readonly Body[], query: PositionQuery): [ResolvedPositionOptions, Sidereal] {
  requirePlainObject(query, PositionError);
  const { zodiac, ...supplied } = query;
  const options = positionOptions(supplied);
  const definition = zodiacDefinition(zodiac);
  for (const body of bodies) {
    if (!isNode(body)) targetId(body, options.planetReference);
    else if (options.origin !== 'geocentric') throw new PositionError('lunar nodes require geocentric origin');
  }
  return [options, definition];
}

export function positions(ephemeris: Ephemeris, bodies: Iterable<Body>, at: Instant, query: PositionQuery): Position[] {
  const list = [...bodies];
  const [options, definition] = prepare(list, query);
  return preparedPositions(ephemeris, list, at, options, definition);
}

export function positionSeries(ephemeris: Ephemeris, body: Body, instants: Iterable<Instant>,
                               query: PositionQuery): Position[] {
  const [options, definition] = prepare([body], query);
  return [...instants].map((instant) => preparedPositions(ephemeris, [body], instant, options, definition)[0]!);
}
