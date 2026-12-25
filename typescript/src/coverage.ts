// SPDX-License-Identifier: MIT
import { JulianDate, secondsFromJ2000, type CalendarDate } from './calendar.js';
import { InvalidSPKError, SPKCoverageError, SPKError } from './errors.js';
import type { SPKSegment } from './spk.js';
import { Instant } from './time.js';

/** A closed interval of TDB seconds from JD 2451545.0. */
export interface CoverageInterval {
  readonly startSeconds: number;
  readonly endSeconds: number;
}

/** Gregorian TDB date and Julian date of a time in TDB seconds, for messages; the seconds outside the calendar's range. */
export function dateLabel(seconds: number): string {
  let julian: JulianDate;
  let date: CalendarDate;
  try {
    julian = JulianDate.fromValue(2451545.0 + seconds / 86400.0);
    date = julian.toCalendar();
  } catch {
    return `${seconds} TDB seconds`;
  }
  const { year, month, day, hour } = date;
  const digits = (value: number, width: number): string => String(value).padStart(width, '0');
  const label = year < 0 ? `-${digits(-year, 3)}` : digits(year, 4);
  return `${label}-${digits(month, 2)}-${digits(day, 2)} ${hour.toFixed(9).padStart(12, '0')}h TDB (JD ${julian.value.toFixed(9)})`;
}

/** Explicit closed TDB support intervals; there is no ephemeris fallback. */
export class KernelCoverage {
  readonly intervals: readonly CoverageInterval[];

  /** Intervals must be finite, ascending and separate. */
  constructor(intervals: readonly CoverageInterval[]) {
    // The copy turns holes, which every() would skip, into undefined.
    const items = Array.isArray(intervals) ? [...intervals] as CoverageInterval[] : [];
    const valid = items.length > 0 && items.every((item, index) =>
      Number.isFinite(item?.startSeconds) && Number.isFinite(item.endSeconds) && item.startSeconds <= item.endSeconds
      && (index === 0 || items[index - 1]!.endSeconds < item.startSeconds));
    if (!valid) throw new SPKError('coverage requires finite, ascending and separate intervals');
    this.intervals = Object.freeze(items.map((interval) => Object.freeze({ ...interval })));
    Object.freeze(this);
  }

  static fullDE440(): KernelCoverage {
    return new KernelCoverage([{ startSeconds: -14200747200.0, endSeconds: 20514081600.0 }]);
  }

  /** Intersect, across targets, the union of each target's segment intervals. */
  static fromSegments(segments: readonly SPKSegment[]): KernelCoverage {
    const groups = new Map<number, CoverageInterval[]>();
    for (const { target, startSeconds, endSeconds } of segments) {
      const group = groups.get(target);
      if (group) group.push({ startSeconds, endSeconds });
      else groups.set(target, [{ startSeconds, endSeconds }]);
    }
    let common: CoverageInterval[] | undefined;
    for (const group of groups.values()) {
      group.sort((a, b) => a.startSeconds - b.startSeconds || a.endSeconds - b.endSeconds);
      const union: CoverageInterval[] = [];
      for (const interval of group) {
        const prior = union[union.length - 1];
        if (prior && interval.startSeconds <= prior.endSeconds) {
          union[union.length - 1] = {
            startSeconds: prior.startSeconds,
            endSeconds: Math.max(prior.endSeconds, interval.endSeconds),
          };
        } else {
          union.push(interval);
        }
      }
      common = common === undefined ? union : common.flatMap((a) => union
        .map((b) => ({
          startSeconds: Math.max(a.startSeconds, b.startSeconds),
          endSeconds: Math.min(a.endSeconds, b.endSeconds),
        }))
        .filter((interval) => interval.startSeconds <= interval.endSeconds));
    }
    if (common === undefined || common.length === 0) {
      throw new InvalidSPKError('kernel has no common coverage across its targets');
    }
    return new KernelCoverage(common);
  }

  get description(): string {
    return this.intervals
      .map((interval) => `${dateLabel(interval.startSeconds)} through ${dateLabel(interval.endSeconds)}`)
      .join('; ');
  }

  /** Throw unless one interval holds the instant, or the whole span through `end`. */
  require(instant: Instant, end: Instant = instant): void {
    if (!(instant instanceof Instant) || !(end instanceof Instant)) throw new SPKError('coverage requires Instant values');
    const first = secondsFromJ2000(instant.tdb);
    const last = secondsFromJ2000(end.tdb);
    if (!this.intervals.some((item) => item.startSeconds <= first && first <= last && last <= item.endSeconds)) {
      throw new SPKCoverageError(
        `request outside kernel coverage; supported range: ${this.description}; no analytic fallback`);
    }
  }
}
