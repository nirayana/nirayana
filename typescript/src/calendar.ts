// SPDX-License-Identifier: MIT
import { CalendarError } from './errors.js';

/** Proleptic calendars with astronomical year numbering. */
export type CalendarSystem = 'gregorian' | 'julian';

function requireSystem(value: unknown): asserts value is CalendarSystem {
  if (value !== 'gregorian' && value !== 'julian') {
    throw new CalendarError("calendar must be 'gregorian' or 'julian'");
  }
}

function requireHour(hour: number): void {
  if (!(Number.isFinite(hour) && 0.0 <= hour && hour < 24.0)) {
    throw new CalendarError('decimal hour must be finite and in [0, 24)');
  }
}

function yearStart(year: number, calendar: CalendarSystem): number {
  const prior = year - 1;
  const result = 365 * prior + Math.floor(prior / 4);
  if (calendar === 'gregorian') {
    return 1721426 + result - Math.floor(prior / 100) + Math.floor(prior / 400);
  }
  return 1721424 + result;
}

function monthDays(year: number, month: number, calendar: CalendarSystem): number {
  if (month === 2) {
    const leap = year % 4 === 0 && (calendar === 'julian' || year % 100 !== 0 || year % 400 === 0);
    return leap ? 29 : 28;
  }
  return month === 4 || month === 6 || month === 9 || month === 11 ? 30 : 31;
}

/** A calendar date with decimal hours since midnight. */
export class CalendarDate {
  readonly year: number;
  readonly month: number;
  readonly day: number;
  readonly hour: number;
  readonly calendar: CalendarSystem;

  constructor(year: number, month: number, day: number, hour = 0.0, calendar: CalendarSystem = 'gregorian') {
    requireSystem(calendar);
    if (![year, month, day].every(Number.isInteger)) {
      throw new CalendarError('year, month, and day must be integers');
    }
    if (Math.abs(year) > 1_000_000) throw new CalendarError('year must be in -1000000...1000000');
    if (month < 1 || month > 12) throw new CalendarError('month must be in 1...12');
    if (day < 1 || day > monthDays(year, month, calendar)) {
      throw new CalendarError('day is invalid for the selected month and calendar');
    }
    requireHour(hour);
    this.year = year;
    this.month = month;
    this.day = day;
    this.hour = hour;
    this.calendar = calendar;
    Object.freeze(this);
  }

  toJulianDate(): JulianDate {
    let dayNumber = yearStart(this.year, this.calendar);
    for (let month = 1; month < this.month; month++) dayNumber += monthDays(this.year, month, this.calendar);
    return new JulianDate(dayNumber + this.day - 1, this.hour);
  }

  /** Monday=0 through Sunday=6. */
  get dayOfWeek(): number {
    return this.toJulianDate().dayOfWeek;
  }
}

/**
 * Integer noon day number and decimal hours since the preceding midnight.
 *
 * The represented JD is `dayNumber - 0.5 + hour / 24`. The split form keeps a
 * calendar input's hour exactly; combining into `value` rounds to binary64.
 */
export class JulianDate {
  readonly dayNumber: number;
  readonly hour: number;

  constructor(dayNumber: number, hour = 0.0) {
    if (!Number.isInteger(dayNumber) || dayNumber < -364_000_000 || dayNumber > 368_000_000) {
      throw new CalendarError('Julian day number is outside the supported calendar range');
    }
    requireHour(hour);
    this.dayNumber = dayNumber;
    this.hour = hour;
    Object.freeze(this);
  }

  static fromValue(value: number): JulianDate {
    if (!(Number.isFinite(value) && -364_000_000 <= value && value <= 368_000_000)) {
      throw new CalendarError('Julian date must be finite and within the calendar range');
    }
    const whole = Math.floor(value);
    const dayNumber = value - whole < 0.5 ? whole : whole + 1;
    return new JulianDate(dayNumber, ((value - dayNumber) + 0.5) * 24.0);
  }

  get value(): number {
    return (this.dayNumber - 0.5) + this.hour / 24.0;
  }

  /** Two-part Julian date: the preceding midnight and the fraction of a day. */
  get parts(): readonly [number, number] {
    return [this.dayNumber - 0.5, this.hour / 24.0];
  }

  /** Monday=0 through Sunday=6. */
  get dayOfWeek(): number {
    return ((this.dayNumber % 7) + 7) % 7;
  }

  addingSeconds(seconds: number): JulianDate {
    if (!Number.isFinite(seconds)) throw new CalendarError('time offset must be finite');
    const hours = this.hour + seconds / 3600.0;
    if (!Number.isFinite(hours) || Math.abs(hours) > 24.0 * 732_000_000) {
      throw new CalendarError('time offset exceeds supported calendar range');
    }
    let carry = Math.floor(hours / 24.0);
    let remainder = hours - carry * 24.0;
    if (remainder >= 24.0) {
      carry += 1;
      remainder = 0.0;
    }
    return new JulianDate(this.dayNumber + carry, remainder);
  }

  toCalendar(calendar: CalendarSystem = 'gregorian'): CalendarDate {
    requireSystem(calendar);
    let low = -1_000_000;
    let high = 1_000_001;
    if (this.dayNumber < yearStart(low, calendar) || this.dayNumber >= yearStart(high, calendar)) {
      throw new CalendarError('Julian date lies outside years -1000000...1000000');
    }
    while (high - low > 1) {
      const middle = Math.floor((low + high) / 2);
      if (yearStart(middle, calendar) <= this.dayNumber) low = middle;
      else high = middle;
    }
    let remaining = this.dayNumber - yearStart(low, calendar);
    let month = 1;
    while (remaining >= monthDays(low, month, calendar)) {
      remaining -= monthDays(low, month, calendar);
      month += 1;
    }
    return new CalendarDate(low, month, remaining + 1, this.hour, calendar);
  }

  /** Gregorian year plus the elapsed fraction of that year. */
  decimalYear(): number {
    const { year } = this.toCalendar();
    const start = yearStart(year, 'gregorian');
    const elapsed = (this.dayNumber - start) + this.hour / 24.0;
    return year + elapsed / (yearStart(year + 1, 'gregorian') - start);
  }
}

/** Order two split dates without combining their parts: negative, zero or positive. */
export function compareDates(a: JulianDate, b: JulianDate): number {
  return a.dayNumber - b.dayNumber || a.hour - b.hour;
}

/** Seconds since JD 2451545.0 in the date's own time scale. */
export function secondsFromJ2000(date: JulianDate): number {
  return ((date.dayNumber - 2451545.0) - 0.5) * 86400.0 + date.hour * 3600.0;
}
