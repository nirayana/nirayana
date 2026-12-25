// SPDX-License-Identifier: MIT
// Structural checks of the future delta T join: continuity, its closed form and its limits. Not accuracy claims.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { CalendarDate, DefaultDeltaT, Instant, JulianDate, TimeError, type ExtrapolationJoin } from 'nirayana';
import { remainingGap } from '../dist/deltaT.js';

const date = (year: number, month = 1, day = 1, hour = 0): JulianDate =>
  new CalendarDate(year, month, day, hour).toJulianDate();
const joined = (extrapolationJoin: ExtrapolationJoin): DefaultDeltaT => new DefaultDeltaT({ extrapolationJoin });

const standard = new DefaultDeltaT();
const endpoint = joined('match_endpoint');
const unshifted = joined('published_unshifted');

// The last row of docs/data/deltat-observed.txt and the row 12 months earlier.
const [last, lastValue] = [date(2026, 4), 69.1330];
const [prior, priorValue] = [date(2025, 4), 69.1471];
const observedRate = (lastValue - priorValue) / (last.decimalYear() - prior.decimalYear());

const parabola = (year: number): number => -320 + (32.5 * ((year - 1825) / 100)) * ((year - 1825) / 100);
const parabolaRate = (year: number): number => 65 * (year - 1825) / 10000;

test('the default join continues the observed value and rate', () => {
  assert.equal(standard.extrapolationJoin, 'match_value_and_rate');
  assert.equal(joined('match_value_and_rate').seconds(date(2100)), standard.seconds(date(2100)));
  assert.throws(() => joined('match_rate' as 'match_endpoint'), TimeError);

  assert.equal(standard.seconds(last), lastValue);
  const [second, day, next] = [1, 86400, 2 * 86400].map((step) => last.addingSeconds(step)) as
    [JulianDate, JulianDate, JulianDate];
  assert.equal(standard.regime(second), 'future_extrapolation');
  assert.ok(Math.abs(standard.seconds(second) - lastValue) < 1e-6);
  const slope = (standard.seconds(next) - standard.seconds(day)) / (next.decimalYear() - day.decimalYear());
  assert.ok(Math.abs(slope - observedRate) < 1e-3);
  assert.ok(Math.abs(slope - parabolaRate(last.decimalYear())) > 1);
  assert.ok(Math.abs(standard.seconds(date(2030)) - lastValue) < 1);
});

test('future values follow the specified rule', () => {
  // A exp(-x/1000) + B exp(-x/20) with A + B the gap to the parabola and -A/1000 - B/20 its rate.
  const start = last.decimalYear();
  const gap = lastValue - parabola(start);
  const b = -(1000 * (observedRate - parabolaRate(start)) + gap) / 49;
  for (const ut of [date(2027), date(2030), date(2050, 6, 15), date(2100), date(2500), date(3500, 3, 1, 6.5)]) {
    const x = ut.decimalYear() - start;
    const expected = parabola(ut.decimalYear()) + (gap - b) * Math.exp(-x / 1000) + b * Math.exp(-x / 20);
    assert.ok(Math.abs(standard.seconds(ut) - expected) < 1e-9, `${ut.decimalYear()}`);
  }
});

test('the gap to the published parabola closes', () => {
  const gaps = [2030, 2100, 2500, 3000, 5000, 9000]
    .map((year) => Math.abs(standard.seconds(date(year)) - unshifted.seconds(date(year))));
  gaps.slice(1).forEach((value, index) => assert.ok(value < gaps[index]!));
  assert.ok(gaps.at(-1)! < 1);
  assert.equal(standard.seconds(date(1_000_000)), parabola(date(1_000_000).decimalYear()));
});

test('the gap closes whatever the observed rate', () => {
  for (const [gap, rate] of [[257.5, -1.32], [257.5, 0.7], [-40, -0.9], [-40, 0.9], [0, 1]] as const) {
    assert.ok(Math.abs(remainingGap(gap, rate, 0) - gap) < 1e-12);
    const slope = (remainingGap(gap, rate, 1e-4) - remainingGap(gap, rate, -1e-4)) / 2e-4;
    assert.ok(Math.abs(slope - rate) < 1e-6);
    const bound = Math.abs(gap) + 25 * (Math.abs(rate) + Math.abs(gap) / 1000);
    for (let years = 0; years < 5000; years += 10) assert.ok(Math.abs(remainingGap(gap, rate, years)) <= bound);
    assert.ok(Math.abs(remainingGap(gap, rate, 20000)) < 1e-5);
  }
});

test('the earlier joins keep their formulas', () => {
  for (const ut of [date(2027), date(2200, 6, 15), date(2500)]) {
    const published = parabola(ut.decimalYear());
    assert.equal(unshifted.seconds(ut), published);
    assert.equal(endpoint.seconds(ut), published + (lastValue - parabola(last.decimalYear())));
  }
  const ancient = date(-1000);
  assert.equal(unshifted.seconds(ancient), parabola(ancient.decimalYear()));
  assert.equal(endpoint.seconds(ancient), parabola(ancient.decimalYear()) + (20371.848 - parabola(-720)));
});

test('the joins differ only where they extrapolate', () => {
  for (const ut of [date(-720), date(1800, 6, 15), date(2000), date(2010, 7, 4), last]) {
    assert.equal(standard.seconds(ut), endpoint.seconds(ut));
    assert.equal(standard.seconds(ut), unshifted.seconds(ut));
  }
  for (const ut of [date(-1000), date(-800, 6, 15), date(-721, 12, 31)]) {
    assert.equal(standard.regime(ut), 'ancient_extrapolation');
    assert.equal(standard.seconds(ut), endpoint.seconds(ut));
  }
});

test('future instants survive a round trip through TT', () => {
  for (const ut of [last, date(2030), date(2200, 6, 15, 12), date(2500, 3, 1, 6.5), date(3500, 1, 1, 18)]) {
    const instant = new Instant(ut);
    const back = Instant.fromTt(instant.tt);
    assert.equal(back.tt, instant.tt);
    assert.ok(Math.abs(back.deltaTSeconds - instant.deltaTSeconds) < 1e-6);
    assert.ok(Math.abs((back.ut.dayNumber - ut.dayNumber) * 86400 + (back.ut.hour - ut.hour) * 3600) < 1e-5);
  }
});

test('the observation handoff has inclusive limits', () => {
  for (const observationStart of [date(1973, 2), date(2019)]) {
    assert.equal(new DefaultDeltaT({ observationStart }).regime(observationStart), 'observed');
  }
  for (const observationStart of [date(1973, 1, 31), date(2019, 1, 2), {} as JulianDate, null as unknown as JulianDate]) {
    assert.throws(() => new DefaultDeltaT({ observationStart }), TimeError);
  }
});
