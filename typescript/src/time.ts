// SPDX-License-Identifier: MIT
import {
  angles, earthOrientation, siderealTime,
  type Angles, type AnglesQuery, type EarthOrientation, type SiderealTimeOptions,
} from './angles.js';
import { CalendarDate, JulianDate, type CalendarSystem } from './calendar.js';
import { ConstantDeltaT, defaultDeltaT, type DeltaTModel } from './deltaT.js';
import { dtdb } from './erfa/dtdb.js';
import { TimeError } from './errors.js';
import { requireKnownKeys } from './options.js';

type Fields = Pick<Instant, 'ut' | 'tt' | 'tdb' | 'deltaTSeconds' | 'tdbMinusTtSeconds'>;

function julian(value: JulianDate | number): JulianDate {
  return value instanceof JulianDate ? value : JulianDate.fromValue(value);
}

/** Check a model before any search, so that an empty result cannot hide a bad one. */
export function requireModel(model: DeltaTModel): void {
  if (typeof model?.seconds !== 'function') throw new TimeError('deltaT must be a model with a seconds method');
}

function evaluate(ut: JulianDate, model: DeltaTModel, exactTt?: JulianDate): Fields {
  requireModel(model);
  const deltaTSeconds = model.seconds(ut);
  if (!Number.isFinite(deltaTSeconds)) throw new TimeError('Delta T model returned non-finite seconds');
  const tt = exactTt ?? ut.addingSeconds(deltaTSeconds);
  const [first, second] = tt.parts;
  const tdbMinusTtSeconds = dtdb(first, second, ut.hour / 24.0, 0.0, 0.0, 0.0);
  return { ut, tt, tdb: tt.addingSeconds(tdbMinusTtSeconds), deltaTSeconds, tdbMinusTtSeconds };
}

export interface CalendarInstantOptions {
  /** Default `gregorian`. */
  readonly calendar?: CalendarSystem | undefined;
  readonly deltaT?: DeltaTModel | undefined;
}

/** One moment in UT1, TT and geocentric TDB. The input scale is UT1, not UTC. */
export class Instant {
  readonly ut: JulianDate;
  readonly tt: JulianDate;
  readonly tdb: JulianDate;
  readonly deltaTSeconds: number;
  readonly tdbMinusTtSeconds: number;

  constructor(ut: JulianDate | number, deltaT: DeltaTModel = defaultDeltaT) {
    const fields = evaluate(julian(ut), deltaT);
    this.ut = fields.ut;
    this.tt = fields.tt;
    this.tdb = fields.tdb;
    this.deltaTSeconds = fields.deltaTSeconds;
    this.tdbMinusTtSeconds = fields.tdbMinusTtSeconds;
    Object.freeze(this);
  }

  static fromCalendar(year: number, month: number, day: number, hour = 0.0,
                      options: CalendarInstantOptions = {}): Instant {
    requireKnownKeys(options, ['calendar', 'deltaT'], TimeError);
    const date = new CalendarDate(year, month, day, hour, options.calendar);
    return new Instant(date.toJulianDate(), options.deltaT);
  }

  /** Invert the UT1 model while preserving the supplied split TT exactly. */
  static fromTt(tt: JulianDate | number, deltaT: DeltaTModel = defaultDeltaT): Instant {
    requireModel(deltaT);
    const exact = julian(tt);
    let ut = exact;
    for (let iteration = 0; iteration < 12; iteration++) {
      const revised = exact.addingSeconds(-deltaT.seconds(ut));
      const error = (revised.dayNumber - ut.dayNumber) * 86400.0 + (revised.hour - ut.hour) * 3600.0;
      ut = revised;
      if (Math.abs(error) <= 1e-6) {
        const instant = Object.create(Instant.prototype) as Instant;
        return Object.freeze(Object.assign(instant, evaluate(ut, deltaT, exact)));
      }
    }
    throw new TimeError('TT to UT1 inversion did not converge within 12 iterations');
  }

  /** IAU 2006/2000A mean/true obliquity and nutation, in degrees at TT. */
  earthOrientation(): EarthOrientation {
    return earthOrientation(this);
  }

  /** Local sidereal hours in [0,24), east positive. */
  siderealTime(options: SiderealTimeOptions = {}): number {
    return siderealTime(this, options);
  }

  /** Ascendant, midheaven, ARMC and whole-sign cusps. */
  angles(query: AnglesQuery): Angles {
    return angles(this, query);
  }
}

/** Shift UT1 by seconds, keeping the original instant's TT minus UT1. */
export function shifted(instant: Instant, seconds: number): Instant {
  return new Instant(instant.ut.addingSeconds(seconds), new ConstantDeltaT(instant.deltaTSeconds));
}
