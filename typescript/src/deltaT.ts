// SPDX-License-Identifier: MIT
import { CalendarDate, compareDates, JulianDate } from './calendar.js';
import { OBSERVED, SPLINE } from './deltaTData.js';
import { TimeError } from './errors.js';
import { requireKnownKeys } from './options.js';

/** A pluggable clock model. */
export interface DeltaTModel {
  /** Return TT minus UT1 in seconds. */
  seconds(ut: JulianDate): number;
}

/** The same TT minus UT1 at every epoch. */
export class ConstantDeltaT implements DeltaTModel {
  readonly value: number;

  constructor(value: number) {
    if (!Number.isFinite(value)) throw new TimeError('constant Delta T must be finite seconds');
    this.value = value;
    Object.freeze(this);
  }

  seconds(_ut?: JulianDate): number {
    return this.value;
  }
}

const joins = ['match_value_and_rate', 'match_endpoint', 'published_unshifted'] as const;

export type ExtrapolationJoin = typeof joins[number];

export type DeltaTRegime = 'ancient_extrapolation' | 'historical_spline' | 'observed' | 'future_extrapolation';

export interface DefaultDeltaTOptions {
  /**
   * After the last observation, continue its value and 12-month rate and return slowly to the published parabola
   * (the default), offset the parabola to meet the table, or leave it as published.
   */
  readonly extrapolationJoin?: ExtrapolationJoin | undefined;
  /** Handoff from spline to observations, from 1973-02-01 through 2019-01-01. */
  readonly observationStart?: JulianDate | undefined;
}

function parabola(year: number): number {
  const centuries = (year - 1825.0) / 100.0;
  return -320.0 + (32.5 * centuries) * centuries;
}

function parabolaRate(year: number): number {
  return (2.0 * 32.5) * (year - 1825.0) / 10000.0;
}

/**
 * Gap to the parabola after `elapsed` years; matches value and rate at zero, then closes.
 *
 * The unusual part of the rate fades over 20 years and the rest over 1000; see docs/TIME.md.
 */
export function remainingGap(gap: number, gapRate: number, elapsed: number): number {
  const fading = (gapRate + gap / 1000.0) / (1.0 / 1000.0 - 1.0 / 20.0);
  return (gap - fading) * Math.exp(-elapsed / 1000.0) + fading * Math.exp(-elapsed / 20.0);
}

function requireDate(ut: unknown): void {
  if (!(ut instanceof JulianDate)) throw new TimeError('Delta T requires a JulianDate');
}

/** Index of the last row whose leading value does not exceed `key`. */
function rowIndex(rows: ReadonlyArray<readonly [number, ...number[]]>, key: number): number {
  let low = 0;
  let high = rows.length;
  while (high - low > 1) {
    const middle = Math.floor((low + high) / 2);
    if (rows[middle]![0] <= key) low = middle;
    else high = middle;
  }
  return low;
}

/**
 * Addendum 2020 spline, USNO observations, 2016 parabolic extrapolation.
 *
 * The future value-and-rate join and the endpoint offsets are project conventions; see docs/TIME.md.
 * Observed input is a fixed snapshot, not a service that updates at runtime.
 */
export class DefaultDeltaT implements DeltaTModel {
  readonly extrapolationJoin: ExtrapolationJoin;
  readonly observationStart: JulianDate;

  constructor(options: DefaultDeltaTOptions = {}) {
    requireKnownKeys(options, ['extrapolationJoin', 'observationStart'], TimeError);
    const { extrapolationJoin = 'match_value_and_rate', observationStart } = options;
    if (!joins.includes(extrapolationJoin)) {
      throw new TimeError('extrapolation join must be match_value_and_rate, match_endpoint, or published_unshifted');
    }
    const first = new JulianDate(OBSERVED[0]![0]);
    const start = observationStart === undefined ? first : observationStart;
    const end = new CalendarDate(2019, 1, 1).toJulianDate();
    if (!(start instanceof JulianDate) || compareDates(start, first) < 0 || compareDates(start, end) > 0) {
      throw new TimeError('observation handoff must be from 1973-02-01 through 2019-01-01');
    }
    this.extrapolationJoin = extrapolationJoin;
    this.observationStart = start;
    Object.freeze(this);
  }

  regime(ut: JulianDate): DeltaTRegime {
    requireDate(ut);
    if (ut.decimalYear() < -720.0) return 'ancient_extrapolation';
    if (compareDates(ut, this.observationStart) < 0) return 'historical_spline';
    const lastDay = OBSERVED[OBSERVED.length - 1]![0];
    if (ut.dayNumber < lastDay || (ut.dayNumber === lastDay && ut.hour === 0.0)) return 'observed';
    return 'future_extrapolation';
  }

  seconds(ut: JulianDate): number {
    requireDate(ut);
    const year = ut.decimalYear();
    const join = this.extrapolationJoin;
    switch (this.regime(ut)) {
      case 'ancient_extrapolation': {
        const value = parabola(year);
        return join === 'published_unshifted' ? value : value + (SPLINE[0]![2] - parabola(SPLINE[0]![0]));
      }
      case 'historical_spline': {
        const [begin, end, a0, a1, a2, a3] = SPLINE[rowIndex(SPLINE, year)]!;
        const t = (year - begin) / (end - begin);
        return ((a3 * t + a2) * t + a1) * t + a0;
      }
      case 'observed': {
        const index = rowIndex(OBSERVED, ut.dayNumber);
        const [day, value] = OBSERVED[index]!;
        const next = OBSERVED[index + 1];
        if (next === undefined) return value;
        const fraction = ((ut.dayNumber - day) + ut.hour / 24.0) / (next[0] - day);
        return value + fraction * (next[1] - value);
      }
      case 'future_extrapolation': {
        const value = parabola(year);
        if (join === 'published_unshifted') return value;
        const [lastDay, lastValue] = OBSERVED[OBSERVED.length - 1]!;
        const lastYear = new JulianDate(lastDay).decimalYear();
        const gap = lastValue - parabola(lastYear);
        if (join === 'match_endpoint') return value + gap;
        const [priorDay, priorValue] = OBSERVED[OBSERVED.length - 13]!;
        const rate = (lastValue - priorValue) / (lastYear - new JulianDate(priorDay).decimalYear());
        return value + remainingGap(gap, rate - parabolaRate(lastYear), year - lastYear);
      }
    }
  }
}

/** Shared immutable instance of the default model. */
export const defaultDeltaT: DeltaTModel = new DefaultDeltaT();
