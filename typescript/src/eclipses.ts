// SPDX-License-Identifier: MIT
// DE440 global shadow geometry; catalogue data is never used at runtime.
import { compareDates, JulianDate, secondsFromJ2000 } from './calendar.js';
import { ConstantDeltaT, defaultDeltaT, type DeltaTModel } from './deltaT.js';
import type { Ephemeris } from './ephemeris.js';
import { obl06 } from './erfa/precession.js';
import { EclipseError, SPKCoverageError } from './errors.js';
import { dot, norm, RADIANS, subtract, type Vector3 } from './math.js';
import { finiteNumber, requireChoice, requirePlainObject, resolveOptions, type Resolved } from './options.js';
import { AU_KM, defaultPositionOptions, direction, sampleContext, unit } from './positions.js';
import { Instant, requireModel } from './time.js';

export type EclipseBody = 'solar' | 'lunar';
export type EclipseKind = 'total' | 'annular' | 'hybrid' | 'partial' | 'penumbral';

/** A solar eclipse at greatest eclipse, or a lunar eclipse at maximum. */
export interface Eclipse {
  readonly body: EclipseBody;
  readonly kind: EclipseKind;
  readonly time: Instant;
}

/** Shadow conventions and search controls, specified in docs/SPEC.md. */
export interface EclipseOptions {
  /** Default `danjon`. */
  readonly shadowEnlargement?: 'danjon' | 'chauvenet' | undefined;
  /** Default 696000. */
  readonly sunRadiusKm?: number | undefined;
  /** Default 6378.137. */
  readonly earthRadiusKm?: number | undefined;
  /** Default 1/298.257223563. */
  readonly earthFlattening?: number | undefined;
  /** Default 0.2725076 Earth radii; penumbral and lunar geometry. */
  readonly moonRadiusKm?: number | undefined;
  /** Default 0.2722810 Earth radii; solar umbra. */
  readonly moonUmbralRadiusKm?: number | undefined;
  /** Default 1.01. */
  readonly danjonFactor?: number | undefined;
  /** Default 1.02. */
  readonly chauvenetFactor?: number | undefined;
  /** Default 0.998340. */
  readonly lunarMeanRadiusFactor?: number | undefined;
  /** Default 0. */
  readonly moonLongitudeOffsetArcsec?: number | undefined;
  /** Default 0. */
  readonly moonLatitudeOffsetArcsec?: number | undefined;
  /** Default 2. */
  readonly scanStepDays?: number | undefined;
  /** Default 0.001. */
  readonly timeToleranceSeconds?: number | undefined;
}

export interface EclipseSearchQuery extends EclipseOptions {
  /** Clock model that labels results in UT1. */
  readonly deltaT?: DeltaTModel | undefined;
}

export interface EclipseQuery extends EclipseSearchQuery {
  /** Restrict the enumeration; both kinds by default. */
  readonly body?: EclipseBody | undefined;
}

export interface NextEclipseQuery extends EclipseSearchQuery {
  /** Search span in days. Default 370. */
  readonly windowDays?: number | undefined;
  /** The method called names the body. */
  readonly body?: never;
}

type ResolvedEclipseOptions = Resolved<EclipseOptions>;

export const defaultEclipseOptions: ResolvedEclipseOptions = Object.freeze({
  shadowEnlargement: 'danjon',
  sunRadiusKm: 696000.0,
  earthRadiusKm: 6378.137,
  earthFlattening: 1.0 / 298.257223563,
  moonRadiusKm: 0.2725076 * 6378.137,
  moonUmbralRadiusKm: 0.2722810 * 6378.137,
  danjonFactor: 1.01,
  chauvenetFactor: 1.02,
  lunarMeanRadiusFactor: 0.998340,
  moonLongitudeOffsetArcsec: 0.0,
  moonLatitudeOffsetArcsec: 0.0,
  scanStepDays: 2.0,
  timeToleranceSeconds: 0.001,
});

function eclipseOptions(supplied: EclipseOptions): ResolvedEclipseOptions {
  const o = resolveOptions(defaultEclipseOptions, supplied, EclipseError);
  requireChoice(o.shadowEnlargement, ['danjon', 'chauvenet'], 'shadowEnlargement', EclipseError);
  for (const [name, value] of Object.entries(defaultEclipseOptions)) {
    if (typeof value === 'number') finiteNumber(o[name as keyof EclipseOptions], name, EclipseError);
  }
  const within = (value: number, low: number, high: number): boolean => low <= value && value <= high;
  if (!within(o.sunRadiusKm, 600000, 800000) || !within(o.earthRadiusKm, 6000, 7000)
      || !within(o.moonRadiusKm, 1500, 2000) || !within(o.moonUmbralRadiusKm, 1500, 2000)
      || !within(o.earthFlattening, 0, 0.01)) {
    throw new EclipseError('invalid eclipse radii or flattening');
  }
  if (!within(o.danjonFactor, 1, 1.05) || !within(o.chauvenetFactor, 1, 1.05)
      || !within(o.lunarMeanRadiusFactor, 0.99, 1)) {
    throw new EclipseError('invalid lunar shadow factors');
  }
  if (Math.max(Math.abs(o.moonLongitudeOffsetArcsec), Math.abs(o.moonLatitudeOffsetArcsec)) > 10) {
    throw new EclipseError('centre offsets must be within 10 arcseconds');
  }
  if (!within(o.scanStepDays, 0.25, 2) || !within(o.timeToleranceSeconds, 0.0001, 0.01)) {
    throw new EclipseError('scan step must be 0.25..2 days; time tolerance 0.0001..0.01 seconds');
  }
  return o;
}

function ttDate(seconds: number): JulianDate {
  const day = Math.floor(seconds / 86400.0);
  return new JulianDate(2451545 + day, 12.0).addingSeconds(seconds - day * 86400.0);
}

type Curve = (seconds: number) => number;

/** Bisect a sign change to the given width. */
function root(evaluate: Curve, first: number, last: number, tolerance: number): number {
  let a = first;
  let b = last;
  let fa = evaluate(a);
  const fb = evaluate(b);
  if (fa === 0) return a;
  if (fb === 0) return b;
  if (!(fa * fb <= 0)) throw new EclipseError('extremum is not bracketed');
  for (let iteration = 0; iteration < 80; iteration++) {
    const c = (a + b) / 2.0;
    if (b - a <= tolerance) return c;
    const fc = evaluate(c);
    if (fc === 0) return c;
    if (fa * fc <= 0) {
      b = c;
    } else {
      a = c;
      fa = fc;
    }
  }
  throw new EclipseError('eclipse refinement did not converge');
}

/** Golden-section search for a minimum. */
function minimum(evaluate: Curve, first: number, last: number, tolerance = 0.01): number {
  const ratio = (Math.sqrt(5.0) - 1.0) / 2.0;
  let a = first;
  let b = last;
  let c = b - ratio * (b - a);
  let d = a + ratio * (b - a);
  let fc = evaluate(c);
  let fd = evaluate(d);
  for (let iteration = 0; iteration < 100; iteration++) {
    if (b - a <= tolerance) return (a + b) / 2.0;
    if (fc < fd) {
      b = d;
      d = c;
      fd = fc;
      c = b - ratio * (b - a);
      fc = evaluate(c);
    } else {
      a = c;
      c = d;
      fc = fd;
      d = a + ratio * (b - a);
      fd = evaluate(d);
    }
  }
  throw new EclipseError('track refinement did not converge');
}

const NO_DELTA_T = new ConstantDeltaT(0);
const POSITION_OPTIONS = Object.freeze({
  ...defaultPositionOptions,
  frame: 'equatorial' as const,
  equinox: 'mean_of_date' as const,
  solarDeflection: false,
});

interface Shadow {
  readonly sun: Vector3;
  readonly moon: Vector3;
  readonly axis: Vector3;
  /** Moon's coordinate along the axis and its offset from it, in km. */
  readonly along: number;
  readonly offset: Vector3;
}

/** Call-local conventions and exact samples; no global caches. */
class ShadowGeometry {
  readonly #ephemeris: Ephemeris;
  readonly #options: ResolvedEclipseOptions;

  constructor(ephemeris: Ephemeris, options: ResolvedEclipseOptions) {
    this.#ephemeris = ephemeris;
    this.#options = options;
  }

  /** Sine-like and cosine-like measures of the Moon's elongation; the first is zero at syzygy. */
  phase(seconds: number): { readonly syzygy: number; readonly alignment: number } {
    // A fixed J2000 ecliptic brackets each new and full Moon independently.
    const instant = new Instant(ttDate(seconds), NO_DELTA_T);
    const m = this.#ephemeris.state(301, 399, instant).position;
    const s = this.#ephemeris.state(10, 399, instant).position;
    const epsilon = obl06(2451545.0, 0.0);
    const cosine = Math.cos(epsilon);
    const sine = Math.sin(epsilon);
    const my = cosine * m[1] + sine * m[2];
    const sy = cosine * s[1] + sine * s[2];
    return { syzygy: m[0] * sy - my * s[0], alignment: dot(m, s) };
  }

  #vector(body: 'sun' | 'moon', instant: Instant, coordinates: Vector3): Vector3 {
    const [longitude, latitude] = [coordinates[0] * RADIANS, coordinates[1] * RADIANS];
    const range = coordinates[2] * AU_KM;
    let [x, y, z] = spherical(longitude, latitude);
    const { moonLongitudeOffsetArcsec, moonLatitudeOffsetArcsec } = this.#options;
    if (body === 'moon' && (moonLongitudeOffsetArcsec !== 0 || moonLatitudeOffsetArcsec !== 0)) {
      // Apply explicit offsets in mean ecliptic coordinates, then restore equatorial.
      const epsilon = obl06(...instant.tt.parts);
      const ce = Math.cos(epsilon);
      const se = Math.sin(epsilon);
      [y, z] = [ce * y + se * z, -se * y + ce * z];
      const lon = Math.atan2(y, x) + moonLongitudeOffsetArcsec * (Math.PI / 648000.0);
      const lat = Math.atan2(z, Math.sqrt(x * x + y * y)) + moonLatitudeOffsetArcsec * (Math.PI / 648000.0);
      [x, y, z] = spherical(lon, lat);
      [y, z] = [ce * y - se * z, se * y + ce * z];
    }
    return [x * range, y * range, z * range];
  }

  shadow(seconds: number, body: EclipseBody): Shadow {
    const instant = new Instant(ttDate(seconds), NO_DELTA_T);
    const context = sampleContext(this.#ephemeris, ['sun', 'moon'], instant, POSITION_OPTIONS);
    const [sun, moon] = (['sun', 'moon'] as const).map((name) =>
      this.#vector(name, instant, direction(this.#ephemeris, name, context, POSITION_OPTIONS))) as [Vector3, Vector3];
    const axis = body === 'solar' ? unit(subtract(moon, sun)) : unit(sun);
    const along = dot(moon, axis);
    const offset: Vector3 = [moon[0] - along * axis[0], moon[1] - along * axis[1], moon[2] - along * axis[2]];
    return { sun, moon, axis, along, offset };
  }

  /** Squared distance from the shadow axis. */
  objective(seconds: number, body: EclipseBody): number {
    const { offset } = this.shadow(seconds, body);
    return dot(offset, offset);
  }

  /** Whether the axis meets the oblate Earth, and the signed umbral radius there. */
  ellipsoid(seconds: number): { readonly discriminant: number; readonly umbra: number } {
    const { sun, moon, axis, along, offset } = this.shadow(seconds, 'solar');
    const o = this.#options;
    const a = o.earthRadiusKm;
    const b = o.earthRadiusKm * (1 - o.earthFlattening);
    const q = (v: Vector3, w: Vector3): number => (v[0] * w[0] + v[1] * w[1]) / (a * a) + v[2] * w[2] / (b * b);
    const aa = q(axis, axis);
    const bb = q(offset, axis);
    const cc = q(offset, offset) - 1.0;
    const discriminant = bb * bb - aa * cc;
    const near = (-bb - Math.sqrt(Math.max(0.0, discriminant))) / aa;
    const path = -along + near;
    const slope = (o.sunRadiusKm - o.moonUmbralRadiusKm) / norm(subtract(sun, moon));
    return { discriminant, umbra: (o.moonUmbralRadiusKm - path * slope) / Math.sqrt(1.0 - slope * slope) };
  }

  classify(seconds: number, body: EclipseBody): EclipseKind | undefined {
    const shadow = this.shadow(seconds, body);
    return body === 'lunar' ? this.#classifyLunar(shadow) : this.#classifySolar(seconds, shadow);
  }

  #classifyLunar({ sun, moon, offset }: Shadow): EclipseKind | undefined {
    const o = this.#options;
    const lunarDistance = norm(moon);
    const solarDistance = norm(sun);
    const moonParallax = Math.asin(o.earthRadiusKm / lunarDistance);
    const sunParallax = Math.asin(o.earthRadiusKm / solarDistance);
    const sunSemidiameter = Math.asin(o.sunRadiusKm / solarDistance);
    const danjon = o.shadowEnlargement === 'danjon';
    const base = (danjon ? o.danjonFactor : o.lunarMeanRadiusFactor) * moonParallax;
    let penumbra = base + sunSemidiameter + sunParallax;
    let umbra = base - sunSemidiameter + sunParallax;
    if (!danjon) {
      penumbra *= o.chauvenetFactor;
      umbra *= o.chauvenetFactor;
    }
    const angular = Math.asin(norm(offset) / lunarDistance);
    const limb = Math.asin(o.moonRadiusKm / lunarDistance);
    if (angular > penumbra + limb) return undefined;
    if (angular > umbra + limb) return 'penumbral';
    return angular <= umbra - limb ? 'total' : 'partial';
  }

  #classifySolar(seconds: number, { sun, moon, axis, along, offset }: Shadow): EclipseKind | undefined {
    const o = this.#options;
    const distance = norm(offset);
    // Radial boundary of the projected oblate ellipsoid in the fundamental plane.
    const a = o.earthRadiusKm;
    const b = o.earthRadiusKm * (1 - o.earthFlattening);
    const polarProjection = Math.sqrt(Math.max(0.0, 1.0 - axis[2] * axis[2]));
    const cosine = distance !== 0 && polarProjection !== 0 ? offset[2] / (distance * polarProjection) : 0.0;
    const minor = Math.sqrt(a * a * axis[2] * axis[2] + b * b * polarProjection * polarProjection);
    const radius = 1.0 / Math.sqrt((1.0 - cosine * cosine) / (a * a) + cosine * cosine / (minor * minor));
    const slope = (o.sunRadiusKm + o.moonRadiusKm) / norm(subtract(sun, moon));
    const penumbra = (o.moonRadiusKm - along * slope) / Math.sqrt(1.0 - slope * slope);
    if (distance > radius + penumbra) return undefined;
    const { discriminant, umbra } = this.ellipsoid(seconds);
    if (discriminant < 0) {
      // Finite umbra/antumbra can graze Earth even with no central track.
      if (distance > radius + Math.abs(umbra)) return 'partial';
      return umbra >= 0 ? 'total' : 'annular';
    }
    // Earth surface range is < 14000 km; its cone-radius change is < 75 km.
    if (Math.abs(umbra) > 100.0) return umbra > 0 ? 'total' : 'annular';
    return this.#classifyTrack(seconds);
  }

  /** Test the umbral radius over the whole central track, including entry and exit. */
  #classifyTrack(seconds: number): EclipseKind {
    const contact = (time: number): number => this.ellipsoid(time).discriminant;
    const begin = root(contact, seconds - 21600.0, seconds, 0.001);
    const end = root(contact, seconds, seconds + 21600.0, 0.001);
    const radius = (time: number): number => this.ellipsoid(time).umbra;
    const grid = Array.from({ length: 9 }, (_, index) => begin + (end - begin) * index / 8.0);
    const samples = grid.map(radius);
    const values = [radius(begin), radius(end), ...samples];
    // Refine interior extrema of both signs between neighbouring samples.
    for (const sign of [-1.0, 1.0]) {
      for (let index = 1; index < 8; index++) {
        const middle = sign * samples[index]!;
        if (middle <= sign * samples[index - 1]! && middle <= sign * samples[index + 1]!) {
          values.push(radius(minimum((time) => sign * radius(time), grid[index - 1]!, grid[index + 1]!)));
        }
      }
    }
    const largest = Math.max(...values);
    if (Math.min(...values) < 0 && largest > 0) return 'hybrid';
    return largest >= 0 ? 'total' : 'annular';
  }
}

function spherical(longitude: number, latitude: number): Vector3 {
  return [
    Math.cos(latitude) * Math.cos(longitude),
    Math.cos(latitude) * Math.sin(longitude),
    Math.sin(latitude),
  ];
}

/** Enumerate solar, lunar or both kinds in the TT-ordered interval (start,end]. */
export function eclipses(ephemeris: Ephemeris, start: Instant, end: Instant, query: EclipseQuery): Eclipse[] {
  requirePlainObject(query, EclipseError);
  const { body, deltaT: model = defaultDeltaT, ...supplied } = query;
  if (!(start instanceof Instant) || !(end instanceof Instant)) {
    throw new EclipseError('start and end must be Instant values');
  }
  if (body !== undefined) requireChoice(body, ['solar', 'lunar'], 'body', EclipseError);
  requireModel(model);
  const options = eclipseOptions(supplied);
  const first = secondsFromJ2000(start.tt);
  const last = secondsFromJ2000(end.tt);
  if (last < first) throw new EclipseError('end must not precede start');
  ephemeris.coverage.require(start, end);
  if (first === last) return [];
  const geometry = new ShadowGeometry(ephemeris, options);
  const step = options.scanStepDays * 86400.0;
  const { startSeconds, endSeconds } = ephemeris.coverage.intervals.find((interval) =>
    interval.startSeconds <= secondsFromJ2000(start.tdb) && secondsFromJ2000(end.tdb) <= interval.endSeconds)!;
  // Two-day padding catches maxima whose longitude syzygy lies outside the request.
  const low = Math.max(Math.floor((first - 2 * 86400) / step) * step, startSeconds + 1000.0);
  const high = Math.min(Math.ceil((last + 2 * 86400) / step) * step, endSeconds - 1000.0);
  if (low > first || high < last) {
    throw new SPKCoverageError('eclipse search requires a 1000-second margin inside kernel coverage');
  }
  const results: Eclipse[] = [];
  let a = low;
  let fa = geometry.phase(a).syzygy;
  while (a < high) {
    const index = Math.floor(a / step);
    // A multiple of the step can divide to just below its index; skip on, or the scan never advances.
    const next = (index + 1) * step;
    const b = Math.min(next > a ? next : (index + 2) * step, high);
    const fb = geometry.phase(b).syzygy;
    if (fa * fb < 0 || fa === 0) {
      const center = root((time) => geometry.phase(time).syzygy, a, b, 60.0);
      const kind: EclipseBody = geometry.phase(center).alignment > 0 ? 'solar' : 'lunar';
      if ((body === undefined || body === kind) && geometry.objective(center, kind) < 20000.0 ** 2) {
        const derivative = (time: number): number =>
          geometry.objective(time + 10.0, kind) - geometry.objective(time - 10.0, kind);
        const peak = root(derivative, Math.max(startSeconds + 1010.0, a - 86400),
          Math.min(endSeconds - 1010.0, b + 86400), options.timeToleranceSeconds);
        // Canonical centisecond output makes repeated next-after calls stable.
        const rounded = Math.floor(peak * 100.0 + 0.5) / 100.0;
        const date = ttDate(rounded);
        if (compareDates(start.tt, date) < 0 && compareDates(date, end.tt) <= 0) {
          const classification = geometry.classify(rounded, kind);
          if (classification !== undefined) {
            results.push({ body: kind, kind: classification, time: Instant.fromTt(date, model) });
          }
        }
      }
    }
    a = b;
    fa = fb;
  }
  return results;
}

/** Return the first eclipse of one kind strictly after an instant, if the window holds one. */
export function nextEclipse(ephemeris: Ephemeris, after: Instant, body: EclipseBody,
                            query: NextEclipseQuery): Eclipse | undefined {
  if (!(after instanceof Instant)) throw new EclipseError('after must be an Instant');
  requirePlainObject(query, EclipseError);
  if (Object.hasOwn(query, 'body')) throw new EclipseError('unknown option body');
  const { windowDays = 370.0, deltaT: model = new ConstantDeltaT(after.deltaTSeconds), ...supplied } = query;
  if (!Number.isFinite(windowDays) || windowDays <= 0 || !Number.isFinite(windowDays * 86400.0)) {
    throw new EclipseError('windowDays must be positive and finite with a finite duration');
  }
  const end = new Instant(after.ut.addingSeconds(windowDays * 86400.0), model);
  return eclipses(ephemeris, after, end, { ...supplied, body, deltaT: model })[0];
}
