// SPDX-License-Identifier: MIT
// IAU sidereal time and explicitly oriented horizon/ecliptic intersections.
// Everything here is independent of the kernel and its coverage.
import { zodiacDefinition, type Sidereal, type Zodiac } from './ayanamsa.js';
import { nut06a } from './erfa/nutation.js';
import { pfw06 } from './erfa/precession.js';
import { fw2m } from './erfa/rotation.js';
import { gmst06, gst06 } from './erfa/siderealTime.js';
import { AngleError, PolarLocationError, UndefinedAscendantError } from './errors.js';
import { DEGREES, HOURS, modulo, RADIANS, wrapDegrees } from './math.js';
import { finiteNumber, requireKnownKeys } from './options.js';
import { Instant } from './time.js';

/** Chart orientation in degrees. */
export interface Angles {
  readonly ascendant: number;
  readonly mc: number;
  /** Local apparent sidereal time as an angle; never shifted by an ayanamsa. */
  readonly armc: number;
  /** Twelve sign boundaries starting with the ascendant's sign. */
  readonly wholeSignCusps: readonly number[];
}

export interface AnglesQuery {
  /** Geographic latitude in degrees, strictly between the poles. */
  readonly latitude: number;
  /** East longitude in degrees; any finite value is reduced modulo 360. */
  readonly longitude: number;
  /** Default `tropical`. */
  readonly zodiac?: Zodiac | undefined;
  /** Elevation does not enter, so an `Observer` is not a query. */
  readonly elevationM?: never;
}

export interface SiderealTimeOptions {
  /** Default `apparent`. */
  readonly kind?: 'mean' | 'apparent' | undefined;
  /** East longitude in degrees, default 0. */
  readonly longitude?: number | undefined;
}

/** IAU 2006/2000A quantities at TT, in degrees. */
export interface EarthOrientation {
  readonly meanObliquity: number;
  readonly trueObliquity: number;
  readonly nutationLongitude: number;
  readonly nutationObliquity: number;
}

interface Location {
  readonly sine: number;
  readonly cosine: number;
  readonly longitude: number;
}

function requireInstant(instant: unknown): asserts instant is Instant {
  if (!(instant instanceof Instant)) {
    throw new AngleError('an Instant with explicit UT1/TT convention is required');
  }
}

function eastLongitude(value: number): number {
  return wrapDegrees(finiteNumber(value, 'longitude', AngleError));
}

function location(query: AnglesQuery): Location {
  requireKnownKeys(query, ['latitude', 'longitude', 'zodiac'], AngleError);
  const { latitude, longitude } = query;
  finiteNumber(latitude, 'latitude', AngleError);
  const east = eastLongitude(longitude);
  if (Math.abs(latitude) > 90) throw new AngleError('latitude must be in [-90,90] degrees');
  if (Math.abs(latitude) === 90) {
    throw new PolarLocationError('angles are undefined at latitude +90 or -90 degrees');
  }
  const radians = latitude * RADIANS;
  return { sine: Math.sin(radians), cosine: Math.cos(radians), longitude: east };
}

function rotation(instant: Instant): { gast: number; obliquity: number; longitudeNutation: number } {
  requireInstant(instant);
  const [first, second] = instant.tt.parts;
  const { gamma, phi, psi, epsilon } = pfw06(first, second);
  const [dpsi, deps] = nut06a(first, second);
  const matrix = fw2m(gamma, phi, psi + dpsi, epsilon + deps);
  return {
    gast: gst06(...instant.ut.parts, first, second, matrix),
    obliquity: epsilon + deps,
    longitudeNutation: dpsi,
  };
}

function localHours(angle: number, longitude: number): number {
  return modulo(angle * HOURS + longitude / 15.0, 24.0);
}

/** Return local IAU 2006/2000A sidereal hours in [0,24), east positive. */
export function siderealTime(at: Instant, options: SiderealTimeOptions = {}): number {
  requireInstant(at);
  requireKnownKeys(options, ['kind', 'longitude'], AngleError);
  const { kind = 'apparent', longitude = 0.0 } = options;
  const east = eastLongitude(longitude);
  if (kind === 'mean') return localHours(gmst06(...at.ut.parts, ...at.tt.parts), east);
  if (kind === 'apparent') return localHours(rotation(at).gast, east);
  throw new AngleError('kind must be mean or apparent');
}

/** Ascendant and upper-meridian midheaven on the true ecliptic, in degrees. */
function geometry(theta: number, epsilon: number, { sine: sinePhi, cosine: cosinePhi }: Location): [number, number] {
  const sine = Math.sin(theta);
  const cosine = Math.cos(theta);
  const tilt = Math.sin(epsilon);
  const flat = Math.cos(epsilon);
  let x = -(flat * cosinePhi * sine + tilt * sinePhi);
  let y = cosinePhi * cosine;
  const length = Math.sqrt(x * x + y * y);
  const east = -x * sine + y * flat * cosine;
  const tolerance = 64.0 * Number.EPSILON;
  if (length <= tolerance || Math.abs(east) <= tolerance * length) {
    throw new UndefinedAscendantError('ecliptic/horizon coincidence or tangency has no unique rising point');
  }
  if (east < 0) {
    x = -x;
    y = -y;
  }
  return [wrapDegrees(Math.atan2(y, x) * DEGREES), wrapDegrees(Math.atan2(sine, flat * cosine) * DEGREES)];
}

function chart(instant: Instant, place: Location, definition: Sidereal): Angles {
  const { gast, obliquity, longitudeNutation } = rotation(instant);
  const armc = localHours(gast, place.longitude) * 15.0;
  const [tropicalAscendant, tropicalMc] = geometry(armc * RADIANS, obliquity, place);
  let offset = definition.degrees(instant);
  if (definition.usesMeanEquinox) offset += longitudeNutation * DEGREES;
  const ascendant = wrapDegrees(tropicalAscendant - offset);
  const mc = wrapDegrees(tropicalMc - offset);
  const first = 30.0 * Math.floor(ascendant / 30.0);
  const wholeSignCusps = Array.from({ length: 12 }, (_, index) => wrapDegrees(first + 30.0 * index));
  return { ascendant, mc, armc, wholeSignCusps };
}

/** Ascendant, midheaven, ARMC and whole-sign cusps. */
export function angles(at: Instant, query: AnglesQuery): Angles {
  return chart(at, location(query), zodiacDefinition(query.zodiac));
}

/** Ordered chart orientations with a common location and zodiac; no frame approximation. */
export function angleSeries(instants: Iterable<Instant>, query: AnglesQuery): Angles[] {
  const place = location(query);
  const definition = zodiacDefinition(query.zodiac);
  return [...instants].map((instant) => chart(instant, place, definition));
}

/** Return mean/true obliquity and nutation in longitude/obliquity, in degrees at TT. */
export function earthOrientation(at: Instant): EarthOrientation {
  requireInstant(at);
  const { epsilon } = pfw06(...at.tt.parts);
  const [longitude, obliquity] = nut06a(...at.tt.parts);
  return {
    meanObliquity: epsilon * DEGREES,
    trueObliquity: (epsilon + obliquity) * DEGREES,
    nutationLongitude: longitude * DEGREES,
    nutationObliquity: obliquity * DEGREES,
  };
}
