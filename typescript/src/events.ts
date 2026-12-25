// SPDX-License-Identifier: MIT
// Topocentric Sun/Moon horizon crossings with explicit atmospheric conventions.
import { JulianDate } from './calendar.js';
import { ConstantDeltaT, DefaultDeltaT, defaultDeltaT, type DeltaTModel } from './deltaT.js';
import type { Ephemeris } from './ephemeris.js';
import { gst06 } from './erfa/siderealTime.js';
import { EventError } from './errors.js';
import { DEGREES, HOURS, modulo, multiply, RADIANS, transpose, wrapDegrees } from './math.js';
import {
  finiteNumber, requireBoolean, requireChoice, requirePlainObject, resolveOptions, type Resolved,
} from './options.js';
import { AU_KM, defaultPositionOptions, direction, orientation, sampleContext } from './positions.js';
import { Instant, requireModel } from './time.js';

export type EventBody = 'sun' | 'moon';

/** A site with geodetic latitude and east longitude in degrees and elevation in metres. */
export class Observer {
  readonly latitude: number;
  readonly longitude: number;
  readonly elevationM: number;
  /** Type only: keeps a look-alike object from compiling where a validated site is required. */
  declare protected readonly nominal: undefined;

  constructor(latitude: number, longitude: number, elevationM = 0.0) {
    if (Math.abs(finiteNumber(latitude, 'latitude', EventError)) > 90) {
      throw new EventError('latitude must be in [-90,90]');
    }
    const east = wrapDegrees(finiteNumber(longitude, 'longitude', EventError));
    finiteNumber(elevationM, 'elevationM', EventError);
    if (elevationM < -1000 || elevationM > 100000) {
      throw new EventError('elevationM must be in [-1000,100000]');
    }
    this.latitude = latitude;
    this.longitude = east;
    this.elevationM = elevationM;
    Object.freeze(this);
  }
}

/** Physical conventions and search controls, specified in docs/RISE-SET.md. */
export interface EventOptions {
  /** Default `upper_limb`. */
  readonly disc?: 'upper_limb' | 'center' | undefined;
  /** Default `bennett`. */
  readonly refraction?: 'none' | 'bennett' | 'constant' | undefined;
  /** Default 1010. */
  readonly pressureHpa?: number | undefined;
  /** Default 10. */
  readonly temperatureC?: number | undefined;
  /** Default `fixed`. `standard_atmosphere` derives pressure from elevation. */
  readonly pressureModel?: 'fixed' | 'standard_atmosphere' | undefined;
  /** Default 0. */
  readonly horizonDegrees?: number | undefined;
  /** Default false. */
  readonly horizonDip?: boolean | undefined;
  /** Default 34 arcminutes; used only by `constant` refraction. */
  readonly constantRefractionDegrees?: number | undefined;
  /** Default 6378137. */
  readonly earthRadiusM?: number | undefined;
  /** Default 1/298.257223563. */
  readonly earthFlattening?: number | undefined;
  /** Default 7.292115e-5. */
  readonly rotationRadiansPerSecond?: number | undefined;
  /** Default 6378137. */
  readonly dipRadiusM?: number | undefined;
  /** Default 695700. */
  readonly sunRadiusKm?: number | undefined;
  /** Default 1737.4. */
  readonly moonRadiusKm?: number | undefined;
  /** Default 3600. */
  readonly scanStepSeconds?: number | undefined;
  /** Default 10. */
  readonly derivativeStepSeconds?: number | undefined;
  /** Default 1e-6. */
  readonly timeToleranceSeconds?: number | undefined;
  /** Default 1e-9. */
  readonly grazingToleranceDegrees?: number | undefined;
  /** Default `automatic`. `scan` disables prediction in `riseSetSeries`. */
  readonly searchStrategy?: 'automatic' | 'scan' | undefined;
}

export interface EventSeriesQuery extends EventOptions {
  /** Clock model for the UT1 times searched. */
  readonly deltaT?: DeltaTModel | undefined;
  /** Each window of a series is one day. */
  readonly windowDays?: never;
}

export interface EventQuery extends EventOptions {
  /** Clock model for the UT1 times searched. */
  readonly deltaT?: DeltaTModel | undefined;
  /** Search span in days, at most 366. Default 1. */
  readonly windowDays?: number | undefined;
}

/** Outcome of a search. Only `event` carries a time and only `no_event` a reason. */
export type EventResult =
  | { readonly status: 'event'; readonly time: Instant }
  | { readonly status: 'always_above' }
  | { readonly status: 'always_below' }
  | { readonly status: 'no_event'; readonly reason: 'opposite_event_only' | 'tangency' };

/** One window of exactly 86400 UT1 seconds. */
export interface RiseSetDay {
  readonly start: Instant;
  readonly rise: EventResult;
  readonly set: EventResult;
}

/** Topocentric altitude in degrees. */
export interface EventAltitude {
  /** Geometric altitude of the disc's center, without refraction. */
  readonly center: number;
  /** Angular radius added by the selected limb. */
  readonly semidiameter: number;
  /** Height above the selected horizon and refraction threshold; zero at an event. */
  readonly clearance: number;
}

type ResolvedEventOptions = Resolved<EventOptions>;

export const defaultEventOptions: ResolvedEventOptions = Object.freeze({
  disc: 'upper_limb',
  refraction: 'bennett',
  pressureHpa: 1010.0,
  temperatureC: 10.0,
  pressureModel: 'fixed',
  horizonDegrees: 0.0,
  horizonDip: false,
  constantRefractionDegrees: 34.0 / 60.0,
  earthRadiusM: 6378137.0,
  earthFlattening: 1.0 / 298.257223563,
  rotationRadiansPerSecond: 7.292115e-5,
  dipRadiusM: 6378137.0,
  sunRadiusKm: 695700.0,
  moonRadiusKm: 1737.4,
  scanStepSeconds: 3600.0,
  derivativeStepSeconds: 10.0,
  timeToleranceSeconds: 1e-6,
  grazingToleranceDegrees: 1e-9,
  searchStrategy: 'automatic',
});

function eventOptions(supplied: EventOptions): ResolvedEventOptions {
  const options = resolveOptions(defaultEventOptions, supplied, EventError);
  requireChoice(options.disc, ['upper_limb', 'center'], 'disc', EventError);
  requireChoice(options.refraction, ['none', 'bennett', 'constant'], 'refraction', EventError);
  requireChoice(options.pressureModel, ['fixed', 'standard_atmosphere'], 'pressureModel', EventError);
  requireChoice(options.searchStrategy, ['automatic', 'scan'], 'searchStrategy', EventError);
  requireBoolean(options.horizonDip, 'horizonDip', EventError);
  for (const [name, value] of Object.entries(defaultEventOptions)) {
    if (typeof value === 'number') finiteNumber(options[name as keyof EventOptions], name, EventError);
  }
  const within = (value: number, low: number, high: number): boolean => low <= value && value <= high;
  if (!within(options.pressureHpa, 0, 2000) || !within(options.temperatureC, -100, 100)) {
    throw new EventError('pressure must be 0..2000 hPa and temperature -100..100 C');
  }
  if (!within(options.horizonDegrees, -30, 89) || !within(options.constantRefractionDegrees, 0, 5)) {
    throw new EventError('horizon must be -30..89 degrees; constant refraction 0..5 degrees');
  }
  if (!within(options.earthRadiusM, 1e6, 1e7) || options.earthFlattening < 0 || options.earthFlattening >= 0.1
      || options.dipRadiusM <= 0) {
    throw new EventError('invalid observer ellipsoid or dip radius');
  }
  if (options.rotationRadiansPerSecond < 0 || options.sunRadiusKm <= 0 || options.moonRadiusKm <= 0) {
    throw new EventError('invalid rotation or body radius');
  }
  if (!within(options.scanStepSeconds, 60, 3600) || !within(options.derivativeStepSeconds, 0.1, 30)) {
    throw new EventError('scan step must be 60..3600 s; derivative step 0.1..30 s');
  }
  if (!within(options.timeToleranceSeconds, 1e-8, 0.01) || !within(options.grazingToleranceDegrees, 0, 1e-4)) {
    throw new EventError('invalid search time or grazing tolerance');
  }
  return options;
}

/** Altitude the disc's selected limb must reach, in degrees. */
function horizonThreshold(observer: Observer, options: ResolvedEventOptions): number {
  let altitude = options.horizonDegrees;
  if (options.horizonDip) {
    altitude -= Math.acos(options.dipRadiusM / (options.dipRadiusM + Math.max(observer.elevationM, 0.0))) * DEGREES;
  }
  let pressure = options.pressureHpa;
  if (options.pressureModel === 'standard_atmosphere') {
    if (observer.elevationM > 11000) {
      throw new EventError('standard_atmosphere pressure model is limited to 11000 m');
    }
    pressure = 1013.25 * (1.0 - (0.0065 / 288.15) * observer.elevationM) ** 5.25588;
  }
  switch (options.refraction) {
    case 'none':
      return altitude;
    case 'constant':
      return altitude - options.constantRefractionDegrees;
    case 'bennett': {
      const a = Math.min(89.0, Math.max(-1.0, altitude));
      const correction = (pressure / 1010.0) * (283.0 / (273.0 + options.temperatureC))
        / (60.0 * Math.tan((a + 7.31 / (a + 4.4)) * RADIANS));
      return altitude - Math.max(0.0, correction);
    }
  }
}

/** Observer quantities that stay fixed throughout one search. */
interface EventGeometry {
  readonly observer: Observer;
  readonly options: ResolvedEventOptions;
  readonly sine: number;
  readonly cosine: number;
  /** Distance from the rotation axis and height above the equator, in km. */
  readonly horizontal: number;
  readonly vertical: number;
  readonly threshold: number;
}

function eventGeometry(observer: Observer, options: ResolvedEventOptions): EventGeometry {
  const phi = observer.latitude * RADIANS;
  const sine = Math.sin(phi);
  const cosine = Math.cos(phi);
  const flattening = options.earthFlattening;
  const n = options.earthRadiusM / Math.sqrt(1.0 - flattening * (2.0 - flattening) * sine * sine);
  return {
    observer,
    options,
    sine,
    cosine,
    horizontal: (n + observer.elevationM) * cosine / 1000.0,
    vertical: (n * (1.0 - flattening) ** 2 + observer.elevationM) * sine / 1000.0,
    threshold: horizonThreshold(observer, options),
  };
}

interface EventSample {
  readonly altitude: EventAltitude;
  /** Hour angle and apparent topocentric declination, in radians. */
  readonly hour: number;
  readonly declination: number;
  /** Altitude rate from Earth rotation alone, in degrees per second. */
  readonly slope: number;
}

const EQUATORIAL = Object.freeze({ ...defaultPositionOptions, frame: 'equatorial' as const });

function eventSample(ephemeris: Ephemeris, body: EventBody, instant: Instant, geometry: EventGeometry): EventSample {
  ephemeris.coverage.require(instant);
  const { observer, options, sine: sp, cosine: cp } = geometry;
  const matrix = orientation(instant, true, false);
  const gast = gst06(...instant.ut.parts, ...instant.tt.parts, matrix);
  const theta = modulo(gast * HOURS + observer.longitude / 15.0, 24.0) * 15.0 * RADIANS;
  const x = geometry.horizontal * Math.cos(theta);
  const y = geometry.horizontal * Math.sin(theta);
  const omega = options.rotationRadiansPerSecond;
  const inverse = transpose(matrix);
  const offset = {
    position: multiply(inverse, [x, y, geometry.vertical]),
    velocity: multiply(inverse, [-omega * y, omega * x, 0.0]),
  };
  const context = sampleContext(ephemeris, [body], instant, EQUATORIAL, undefined, offset, matrix);
  const [rightAscension, dec, distance] = direction(ephemeris, body, context, EQUATORIAL);
  const hour = theta - rightAscension * RADIANS;
  const declination = dec * RADIANS;
  const sd = Math.sin(declination);
  const cd = Math.cos(declination);
  const sh = Math.sin(hour);
  const ch = Math.cos(hour);
  const up = sp * sd + cp * cd * ch;
  const east = -cd * sh;
  const north = cp * sd - sp * cd * ch;
  const level = Math.sqrt(east * east + north * north);
  const center = Math.atan2(up, level) * DEGREES;
  const ratio = (body === 'sun' ? options.sunRadiusKm : options.moonRadiusKm) / (distance * AU_KM);
  if (!(0 <= ratio && ratio < 1)) throw new EventError('body radius must be smaller than observer distance');
  const semidiameter = options.disc === 'upper_limb' ? Math.asin(ratio) * DEGREES : 0.0;
  return {
    altitude: { center, semidiameter, clearance: center + semidiameter - geometry.threshold },
    hour,
    declination,
    slope: level === 0 ? 0 : -cp * cd * sh / level * (360.0 / 86400.0),
  };
}

function requireBody(body: unknown): asserts body is EventBody {
  if (body !== 'sun' && body !== 'moon') throw new EventError('rise/set supports sun and moon');
}

export function eventAltitude(ephemeris: Ephemeris, body: EventBody, at: Instant, observer: Observer,
                              supplied: EventOptions): EventAltitude {
  const options = eventOptions(supplied);
  requireBody(body);
  if (!(observer instanceof Observer) || !(at instanceof Instant)) {
    throw new EventError('event altitude requires Observer and Instant values');
  }
  return eventSample(ephemeris, body, at, eventGeometry(observer, options)).altitude;
}

/** Safeguarded weighted secant steps; only a verified narrow bracket terminates. */
function bracketRoot(evaluate: (seconds: number) => number, first: number, last: number, tolerance: number): number {
  let low = first;
  let high = last;
  let left = evaluate(low);
  let right = evaluate(high);
  let weightedLeft = left;
  let weightedRight = right;
  let previous = Infinity;
  let side = 0;
  for (let iteration = 0; iteration < 100; iteration++) {
    if (high - low <= tolerance) return (low + high) / 2.0;
    let candidate = low + (high - low) * (-weightedLeft) / (weightedRight - weightedLeft);
    if (!(low < candidate && candidate < high) || iteration % 8 === 7) candidate = (low + high) / 2.0;
    const value = evaluate(candidate);
    if (value === 0) return candidate;
    if (Math.abs(candidate - previous) <= 4 * tolerance) {
      const a = Math.max(low, candidate - tolerance / 2);
      const b = Math.min(high, candidate + tolerance / 2);
      if (evaluate(a) * evaluate(b) <= 0) return (a + b) / 2.0;
    }
    previous = candidate;
    if (left * value <= 0) {
      high = candidate;
      right = value;
      weightedRight = value;
      weightedLeft = side === 1 ? weightedLeft * 0.5 : left;
      side = 1;
    } else {
      low = candidate;
      left = value;
      weightedLeft = value;
      weightedRight = side === -1 ? weightedRight * 0.5 : right;
      side = -1;
    }
  }
  throw new EventError('root refinement did not converge');
}

type Pair = readonly [rise: number, set: number];

function isBuiltInModel(model: DeltaTModel): boolean {
  const prototype: unknown = Object.getPrototypeOf(model);
  return prototype === ConstantDeltaT.prototype || prototype === DefaultDeltaT.prototype;
}

/**
 * Predict one day's sunrise and sunset, refining both on the full altitude model.
 * Returns undefined whenever a safety check fails, so the caller scans instead.
 */
function solarCrossings(ephemeris: Ephemeris, after: Instant, geometry: EventGeometry, model: DeltaTModel,
                        seeds: Pair | undefined): Pair | undefined {
  const { options } = geometry;
  if (options.searchStrategy !== 'automatic' || !isBuiltInModel(model)) return undefined;
  for (const name of ['earthRadiusM', 'earthFlattening', 'rotationRadiansPerSecond', 'sunRadiusKm'] as const) {
    if (options[name] !== defaultEventOptions[name]) return undefined;
  }
  const sample = (seconds: number): EventSample =>
    eventSample(ephemeris, 'sun', new Instant(after.ut.addingSeconds(seconds), model), geometry);
  /** Cosine of the hour angle at the threshold, if the crossing is well conditioned. */
  const crossingCosine = ({ altitude, declination }: EventSample): number | undefined => {
    const target = geometry.threshold - altitude.semidiameter;
    if (Math.abs(target) > 2 || Math.abs(declination) > 25 * Math.PI / 180) return undefined;
    const cosine = (Math.sin(target * Math.PI / 180) - geometry.sine * Math.sin(declination))
      / (geometry.cosine * Math.cos(declination));
    return Number.isFinite(cosine) && Math.abs(cosine) < 0.9 ? cosine : undefined;
  };
  let guesses = seeds;
  if (guesses === undefined) {
    const middle = sample(43200);
    const cosine = crossingCosine(middle);
    if (cosine === undefined) return undefined;
    const angle = Math.acos(cosine);
    const guess = (goal: number): number => {
      let difference = (goal - middle.hour) % (2 * Math.PI);
      if (difference > Math.PI) difference -= 2 * Math.PI;
      if (difference < -Math.PI) difference += 2 * Math.PI;
      return 43200 + difference * (86400 / (2 * Math.PI));
    };
    guesses = [guess(-angle), guess(angle)];
  }
  const refine = (guess: number, sign: 1 | -1): number | undefined => {
    let time = guess;
    let previous: { readonly time: number; readonly clearance: number } | undefined;
    for (let iteration = 0; iteration < 8; iteration++) {
      if (!(600 < time && time < 85800)) return undefined;
      const value = sample(time);
      if (crossingCosine(value) === undefined || sign * value.slope <= 0.0005) return undefined;
      const { clearance } = value.altitude;
      let derivative = value.slope;
      if (previous !== undefined && Math.abs(time - previous.time) > 0.001) {
        const secant = (clearance - previous.clearance) / (time - previous.time);
        if (secant * derivative > 0 && Math.abs(secant / derivative - 1) < 0.1) derivative = secant;
      }
      const correction = clearance / derivative;
      if (Math.abs(correction) <= options.timeToleranceSeconds / 8) return time;
      if (Math.abs(correction) >= 1800) return undefined;
      previous = { time, clearance };
      time -= correction;
    }
    return undefined;
  };
  const rise = refine(guesses[0], 1);
  if (rise === undefined) return undefined;
  const set = refine(guesses[1], -1);
  if (set === undefined || Math.abs(rise - set) <= 3600) return undefined;
  return [rise, set];
}

interface Search {
  readonly ephemeris: Ephemeris;
  readonly body: EventBody;
  readonly observer: Observer;
  readonly options: ResolvedEventOptions;
  readonly model: DeltaTModel;
}

type EventPair = readonly [rise: EventResult, set: EventResult];

interface Crossing {
  readonly kind: 'rise' | 'set';
  readonly time: number;
}

function scanEvents(search: Search, after: Instant, window: number, geometry: EventGeometry): EventPair {
  const { ephemeris, body, options, model } = search;
  const instant = (seconds: number): Instant => new Instant(after.ut.addingSeconds(seconds), model);
  const step = options.derivativeStepSeconds;
  const samples = new Map<number, number>();
  const value = (seconds: number): number => {
    let sample = samples.get(seconds);
    if (sample === undefined) {
      sample = eventSample(ephemeris, body, instant(seconds), geometry).altitude.clearance;
      samples.set(seconds, sample);
    }
    return sample;
  };
  const slope = (seconds: number): number => (value(seconds + step) - value(seconds - step)) / (2.0 * step);

  // Locate every altitude extremum, so that each interval between them is monotonic.
  const divisions = Math.max(1, Math.ceil(window / options.scanStepSeconds));
  const extrema: number[] = [];
  let left = 0.0;
  let prior = slope(0.0);
  for (let index = 1; index <= divisions; index++) {
    const right = window * index / divisions;
    const current = slope(right);
    if (prior * current < 0) extrema.push(bracketRoot(slope, left, right, options.timeToleranceSeconds));
    else if (current === 0) extrema.push(right);
    left = right;
    prior = current;
  }
  const points = [...new Set([0.0, window, ...extrema])].sort((a, b) => a - b);
  const values = points.map(value);
  const tolerance = options.grazingToleranceDegrees;
  if (Math.abs(values[0]!) <= Math.max(tolerance, Math.abs(slope(0.0)) * options.timeToleranceSeconds)) {
    values[0] = 0.0;
  }
  const endTolerance = Math.max(tolerance, Math.abs(slope(window)) * options.timeToleranceSeconds);
  let tangency = values.slice(1, -1).some((altitude) => Math.abs(altitude) <= tolerance);
  let crossings: Crossing[] = [];
  for (let index = 0; index + 1 < points.length; index++) {
    const right = points[index + 1]!;
    const a = values[index]!;
    const b = values[index + 1]!;
    if (a * b < 0 && Math.abs(a) > tolerance && Math.abs(b) > tolerance) {
      const time = bracketRoot(value, points[index]!, right, options.timeToleranceSeconds);
      crossings.push({ kind: b > a ? 'rise' : 'set', time });
    } else if (right === window && Math.abs(b) <= endTolerance) {
      const derivative = slope(right);
      if (Math.abs(derivative) <= tolerance) tangency = true;
      else if (Math.abs(a) > tolerance) crossings.push({ kind: derivative > 0 ? 'rise' : 'set', time: right });
    }
  }
  crossings = crossings.filter(({ time }) => time > options.timeToleranceSeconds);
  const classified = [...values];
  if (Math.abs(classified[0]!) <= tolerance && !tangency) classified[0] = value(points[1]! / 2.0);
  const result = (kind: 'rise' | 'set'): EventResult => {
    const matches = crossings.filter((crossing) => crossing.kind === kind).map(({ time }) => time);
    if (matches.length > 0) return { status: 'event', time: instant(Math.min(...matches)) };
    if (tangency) return { status: 'no_event', reason: 'tangency' };
    if (crossings.length > 0) return { status: 'no_event', reason: 'opposite_event_only' };
    if (Math.min(...classified) > tolerance) return { status: 'always_above' };
    if (Math.max(...classified) < -tolerance) return { status: 'always_below' };
    return { status: 'no_event', reason: 'tangency' };
  };
  return [result('rise'), result('set')];
}

function prepareWindow(search: Search, after: Instant, window: number): EventGeometry {
  const { ephemeris, observer, options, model } = search;
  const step = options.derivativeStepSeconds;
  ephemeris.coverage.require(new Instant(after.ut.addingSeconds(-step), model),
    new Instant(after.ut.addingSeconds(window + step), model));
  return eventGeometry(observer, options);
}

/** Return the first rise and the first set in one common window. */
export function searchEvents(ephemeris: Ephemeris, body: EventBody, after: Instant, observer: Observer,
                             query: EventQuery): EventPair {
  requirePlainObject(query, EventError);
  const { windowDays = 1.0, deltaT, ...supplied } = query;
  const options = eventOptions(supplied);
  requireBody(body);
  if (!(after instanceof Instant) || !(observer instanceof Observer)) {
    throw new EventError('event search requires Instant and Observer values');
  }
  const window = finiteNumber(windowDays, 'windowDays', EventError) * 86400.0;
  if (window <= 0 || window > 366 * 86400) throw new EventError('windowDays must be positive and at most 366');
  const model = deltaT === undefined ? new ConstantDeltaT(after.deltaTSeconds) : deltaT;
  const search = { ephemeris, body, observer, options, model };
  return scanEvents(search, after, window, prepareWindow(search, after, window));
}

/** Forward-extrapolation weights by history length, most recent day first. */
const EXTRAPOLATION = [
  [], [1], [2, -1], [3, -3, 1], [4, -6, 4, -1], [5, -10, 10, -5, 1], [6, -15, 20, -15, 6, -1],
] as const;

function extrapolate(history: readonly Pair[]): Pair | undefined {
  if (history.length === 0) return undefined;
  const weights = EXTRAPOLATION[history.length]!;
  const component = (index: 0 | 1): number =>
    weights.reduce((sum: number, weight, age) => sum + weight * history[history.length - 1 - age]![index], 0);
  return [component(0), component(1)];
}

/** Daily windows of exactly 86400 UT1 seconds, sharing the rise/set search. */
export function riseSetSeries(ephemeris: Ephemeris, body: EventBody, start: Instant | JulianDate | number,
                              days: number, observer: Observer, query: EventSeriesQuery): RiseSetDay[] {
  if (!Number.isInteger(days) || days < 0 || days > 366) {
    throw new EventError('days must be an integer from 0 to 366');
  }
  requirePlainObject(query, EventError);
  const { deltaT: model = defaultDeltaT, ...supplied } = query;
  requireModel(model);
  const options = eventOptions(supplied);
  requireBody(body);
  if (!(observer instanceof Observer)) throw new EventError('event series requires an Observer');
  const search = { ephemeris, body, observer, options, model };
  let beginning: JulianDate;
  if (start instanceof Instant) beginning = start.ut;
  else beginning = start instanceof JulianDate ? start : JulianDate.fromValue(start);
  const results: RiseSetDay[] = [];
  let history: Pair[] = [];
  for (let day = 0; day < days; day++) {
    const instant = new Instant(beginning.addingSeconds(day * 86400.0), model);
    const geometry = prepareWindow(search, instant, 86400.0);
    const roots = body === 'sun'
      ? solarCrossings(ephemeris, instant, geometry, model, extrapolate(history)) : undefined;
    const event = (seconds: number): EventResult =>
      ({ status: 'event', time: new Instant(instant.ut.addingSeconds(seconds), model) });
    const [rise, set] = roots ? [event(roots[0]), event(roots[1])] : scanEvents(search, instant, 86400.0, geometry);
    if (rise.status === 'event' && set.status === 'event') {
      const elapsed = ({ ut }: Instant): number =>
        (ut.dayNumber - instant.ut.dayNumber) * 86400 + (ut.hour - instant.ut.hour) * 3600;
      history = [...history, [elapsed(rise.time), elapsed(set.time)] as const].slice(-6);
    } else {
      history = [];
    }
    results.push({ start: instant, rise, set });
  }
  return results;
}
