// SPDX-License-Identifier: MIT
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { CalendarDate, CalendarError, JulianDate } from 'nirayana';

test('known epochs and split precision', () => {
  assert.equal(new CalendarDate(2000, 1, 1, 12).toJulianDate().value, 2451545.0);
  assert.equal(new CalendarDate(-4712, 1, 1, 12, 'julian').toJulianDate().value, 0.0);
  const date = new CalendarDate(2024, 2, 29, 12.123456789);
  assert.deepEqual(date.toJulianDate().toCalendar(), date);
  assert.equal(new CalendarDate(2000, 1, 1).dayOfWeek, 5);
});

test('calendar round trips in both systems', () => {
  for (const calendar of ['gregorian', 'julian'] as const) {
    for (let dayNumber = -1_000_000; dayNumber < 4_000_000; dayNumber += 9973) {
      const date = new JulianDate(dayNumber, 6.25);
      assert.deepEqual(date.toCalendar(calendar).toJulianDate(), date);
    }
  }
});

test('an offset too small to represent does not reach hour 24', () => {
  assert.deepEqual(new JulianDate(5, 0).addingSeconds(-1e-14), new JulianDate(5, 0));
});

test('invalid fields throw typed errors', () => {
  const invalid: (() => unknown)[] = [
    () => new CalendarDate(2023, 2, 29), () => new CalendarDate(1900, 2, 29), () => new CalendarDate(2000, 13, 1),
    () => new CalendarDate(2000, 1, 1.5), () => new CalendarDate(2000, 1, 1, 24), () => new CalendarDate(2000, 1, 1, NaN),
    () => new CalendarDate(1_000_001, 1, 1), () => new CalendarDate(2000, 1, 1, 0, 'lunar' as 'julian'),
    () => new JulianDate(0.5), () => JulianDate.fromValue(Infinity), () => new JulianDate(0).addingSeconds(NaN),
    () => new JulianDate(368_000_000).toCalendar(),
  ];
  for (const attempt of invalid) assert.throws(attempt, CalendarError);
  assert.doesNotThrow(() => new CalendarDate(1900, 2, 29, 0, 'julian'));
});
