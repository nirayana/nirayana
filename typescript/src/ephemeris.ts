// SPDX-License-Identifier: MIT
import {
  angles, angleSeries, siderealTime, type Angles, type AnglesQuery, type SiderealTimeOptions,
} from './angles.js';
import { Ayanamsa, type AyanamsaName, type AyanamsaOptions } from './ayanamsa.js';
import { secondsFromJ2000, type JulianDate } from './calendar.js';
import { KernelCoverage } from './coverage.js';
import {
  eclipses, nextEclipse, type Eclipse, type EclipseQuery, type NextEclipseQuery,
} from './eclipses.js';
import {
  eventAltitude, riseSetSeries, searchEvents,
  type EventAltitude, type EventBody, type EventOptions, type EventQuery, type EventResult,
  type EventSeriesQuery, type Observer, type RiseSetDay,
} from './events.js';
import { positions, positionSeries, type Body, type Position, type PositionQuery } from './positions.js';
import { SPK, type StateVector } from './spk.js';
import type { Instant } from './time.js';

/** Immutable geometric and apparent ephemeris over one SPK kernel held in memory. */
export class Ephemeris {
  readonly kernel: SPK;
  readonly coverage: KernelCoverage;

  constructor(kernel: SPK | ArrayBuffer | Uint8Array) {
    this.kernel = kernel instanceof SPK ? kernel : new SPK(kernel);
    this.coverage = KernelCoverage.fromSegments(this.kernel.segments);
    Object.freeze(this);
  }

  /** Return the J2000 Cartesian target-minus-center state in km and km/s at the instant's TDB. */
  state(target: number, center: number, at: Instant): StateVector {
    this.coverage.require(at);
    return this.kernel.state(target, center, secondsFromJ2000(at.tdb));
  }

  /** Return apparent spherical coordinates and daily rates; see docs/POSITIONS.md. */
  position(body: Body, at: Instant, query: PositionQuery = {}): Position {
    return positions(this, [body], at, query)[0]!;
  }

  /** Evaluate bodies in input order, sharing one reception and two speed-sample contexts. */
  positions(bodies: Iterable<Body>, at: Instant, query: PositionQuery = {}): Position[] {
    return positions(this, bodies, at, query);
  }

  /** Evaluate one body at ordered instants with common conventions. */
  positionSeries(body: Body, instants: Iterable<Instant>, query: PositionQuery = {}): Position[] {
    return positionSeries(this, body, instants, query);
  }

  /** Ayanamsa in degrees; independent of kernel coverage. */
  ayanamsa(name: AyanamsaName, at: Instant, options: AyanamsaOptions = {}): number {
    return new Ayanamsa(name, options).degrees(at);
  }

  /** Local sidereal hours; independent of kernel coverage. */
  siderealTime(at: Instant, options: SiderealTimeOptions = {}): number {
    return siderealTime(at, options);
  }

  /** Chart angles; independent of kernel coverage. */
  angles(at: Instant, query: AnglesQuery): Angles {
    return angles(at, query);
  }

  /** Ordered chart angles for one location; independent of kernel coverage. */
  angleSeries(instants: Iterable<Instant>, query: AnglesQuery): Angles[] {
    return angleSeries(instants, query);
  }

  /** Topocentric center altitude, limb semidiameter and event clearance, in degrees. */
  eventAltitude(body: EventBody, at: Instant, observer: Observer, options: EventOptions = {}): EventAltitude {
    return eventAltitude(this, body, at, observer, options);
  }

  /** First rise in (after, after + windowDays]. Keeps the instant's delta T unless a model is given. */
  nextRise(body: EventBody, after: Instant, observer: Observer, query: EventQuery = {}): EventResult {
    return searchEvents(this, body, after, observer, query)[0];
  }

  /** First set in (after, after + windowDays]. Keeps the instant's delta T unless a model is given. */
  nextSet(body: EventBody, after: Instant, observer: Observer, query: EventQuery = {}): EventResult {
    return searchEvents(this, body, after, observer, query)[1];
  }

  /** Rise and set for up to 366 consecutive windows of exactly 86400 UT1 seconds. */
  riseSetSeries(body: EventBody, start: Instant | JulianDate | number, days: number, observer: Observer,
                query: EventSeriesQuery = {}): RiseSetDay[] {
    return riseSetSeries(this, body, start, days, observer, query);
  }

  /** Enumerate eclipses in the TT-ordered interval (start, end]. */
  eclipses(start: Instant, end: Instant, query: EclipseQuery = {}): Eclipse[] {
    return eclipses(this, start, end, query);
  }

  /** First solar eclipse strictly after an instant, or undefined if the window holds none. */
  nextSolarEclipse(after: Instant, query: NextEclipseQuery = {}): Eclipse | undefined {
    return nextEclipse(this, after, 'solar', query);
  }

  /** First lunar eclipse strictly after an instant, or undefined if the window holds none. */
  nextLunarEclipse(after: Instant, query: NextEclipseQuery = {}): Eclipse | undefined {
    return nextEclipse(this, after, 'lunar', query);
  }
}
