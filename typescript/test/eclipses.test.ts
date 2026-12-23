// SPDX-License-Identifier: MIT
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  ConstantDeltaT, EclipseError, Instant, JulianDate, SPKCoverageError, TimeError, type EclipseOptions,
} from 'nirayana';
import { elapsedSeconds, subset } from './fixtures.ts';

const deltaT = new ConstantDeltaT(0);
const epoch = (year: number, month = 1, day = 1): Instant => Instant.fromCalendar(year, month, day, 0, { deltaT });
const near = (at: Instant, seconds: number): Instant => Instant.fromTt(at.tt.addingSeconds(seconds), deltaT);

test('the start is exclusive, the end inclusive and next walks the enumeration', () => {
  const events = subset.eclipses(epoch(2023), epoch(2025), { deltaT });
  assert.ok(events.length >= 8);
  for (const event of events) {
    assert.deepEqual(subset.eclipses(near(event.time, -0.001), event.time, { body: event.body, deltaT }), [event]);
    assert.deepEqual(subset.eclipses(event.time, near(event.time, 0.001), { body: event.body }), []);
  }
  for (const [body, next] of [['solar', 'nextSolarEclipse'], ['lunar', 'nextLunarEclipse']] as const) {
    let at = epoch(2023);
    for (const event of events.filter((item) => item.body === body)) {
      assert.deepEqual(subset[next](at), event);
      at = event.time;
    }
  }
});

test('July 2000 holds three eclipses and no scan step skips one', () => {
  const kinds = (options: EclipseOptions) =>
    subset.eclipses(epoch(2000), epoch(2001), { ...options, deltaT }).map(({ body, kind }) => [body, kind]);
  assert.deepEqual(subset.eclipses(epoch(2000, 7), epoch(2000, 8)).map(({ body }) => body), ['solar', 'lunar', 'solar']);
  assert.deepEqual(kinds({ scanStepDays: 0.25 }), kinds({}));
  assert.deepEqual(kinds({ scanStepDays: 1 }), kinds({}));
});

test('a step whose multiples round down still advances', { timeout: 10_000 }, () => {
  const start = new Instant(2449958.4969290737, deltaT);
  const end = new Instant(2450040.1184, deltaT);
  const summary = (options: EclipseOptions) =>
    subset.eclipses(start, end, { ...options, deltaT }).map(({ body, kind }) => [body, kind]);
  assert.deepEqual(summary({ scanStepDays: 0.8023039779527091 }), summary({}));
});

test('empty windows, and TT kept under a different delta T', () => {
  assert.deepEqual(subset.eclipses(epoch(2025), epoch(2025)), []);
  assert.equal(subset.nextSolarEclipse(epoch(2025), { windowDays: 1 }), undefined);
  const zero = subset.eclipses(epoch(2024), epoch(2025), { deltaT });
  const shifted = subset.eclipses(epoch(2024), epoch(2025), { deltaT: new ConstantDeltaT(300) });
  zero.forEach((event, index) => {
    assert.deepEqual(event.time.tt, shifted[index]!.time.tt);
    assert.ok(Math.abs(elapsedSeconds(event.time, shifted[index]!.time) - 300) < 1e-6);
  });
});

test('the Chauvenet rule adds the August 2016 penumbral eclipse', () => {
  const [start, end] = [epoch(2016, 8, 17), epoch(2016, 8, 20)];
  assert.deepEqual(subset.eclipses(start, end, { body: 'lunar' }), []);
  const events = subset.eclipses(start, end, { body: 'lunar', shadowEnlargement: 'chauvenet' });
  assert.deepEqual(events.map(({ kind }) => kind), ['penumbral']);
});

test('invalid options, intervals and coverage fail', () => {
  const bad: Record<string, unknown>[] = [{ scanStepDays: 0 }, { scanStepDays: 3 }, { timeToleranceSeconds: 0 },
    { sunRadiusKm: NaN }, { earthFlattening: true }, { danjonFactor: Infinity }, { shadowEnlargement: 'unknown' },
    { moonLongitudeOffsetArcsec: 11 }, { moonLatitudeOffsetArcsec: '0' }, { bogus: 1 }, { body: 'mars' }];
  for (const query of bad) {
    assert.throws(() => subset.eclipses(epoch(2025), epoch(2026), query as EclipseOptions), EclipseError, JSON.stringify(query));
  }
  assert.throws(() => subset.eclipses(epoch(2026), epoch(2025)), EclipseError);
  assert.throws(() => subset.nextLunarEclipse(epoch(2025), { windowDays: -1 }), EclipseError);
  for (const year of [1980, 1990, 2050]) {
    assert.throws(() => subset.eclipses(epoch(year), epoch(year + 1)), SPKCoverageError);
  }
});

test('fromTt keeps the split date and rejects an unstable model', () => {
  const date = new JulianDate(2451545, 12.123456789);
  assert.deepEqual(Instant.fromTt(date, new ConstantDeltaT(64.25)).tt, date);
  const oscillating = { seconds: (ut: JulianDate) => ut.dayNumber === date.dayNumber && ut.hour === date.hour ? 100 : 0 };
  assert.throws(() => Instant.fromTt(date, oscillating), TimeError);
});
