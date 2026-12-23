// SPDX-License-Identifier: MIT
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  ConstantDeltaT, EventError, Instant, Observer, SPKCoverageError, type EventOptions, type EventResult,
} from 'nirayana';
import { elapsedSeconds, shift, subset } from './fixtures.ts';

const epoch = (month = 3, day = 21, hour = 0): Instant =>
  Instant.fromCalendar(2026, month, day, hour, { deltaT: new ConstantDeltaT(69) });

function time(result: EventResult): Instant {
  assert.equal(result.status, 'event');
  return (result as Extract<EventResult, { status: 'event' }>).time;
}

test('statuses and crossing directions agree with a sampled altitude curve', () => {
  const start = epoch(6);
  for (const body of ['sun', 'moon'] as const) {
    for (const latitude of [0, 45, -45, 60, -60, 80, -80, 90, -90]) {
      const observer = new Observer(latitude, 0);
      const clearance = (at: Instant): number => subset.eventAltitude(body, at, observer).clearance;
      const sampled = Array.from({ length: 97 }, (_, i) => clearance(shift(start, i * 900)));
      const results = { rise: subset.nextRise(body, start, observer), set: subset.nextSet(body, start, observer) };
      for (const [kind, result] of Object.entries(results)) {
        if (result.status === 'event') {
          const elapsed = elapsedSeconds(result.time, start);
          assert.ok(0 < elapsed && elapsed <= 86400);
          assert.ok(Math.abs(clearance(result.time)) < 1e-7);
          const sign = kind === 'rise' ? 1 : -1;
          assert.ok(sign * clearance(shift(result.time, -1)) < 0 && sign * clearance(shift(result.time, 1)) > 0);
        } else if (result.status === 'always_above') {
          assert.ok(Math.min(...sampled) > 0);
        } else if (result.status === 'always_below') {
          assert.ok(Math.max(...sampled) < 0);
        } else {
          assert.equal(result.reason, 'opposite_event_only');
          assert.ok(Math.min(...sampled) < 0 && Math.max(...sampled) > 0);
        }
      }
    }
  }
});

test('the window start is exclusive and its end inclusive', () => {
  const observer = new Observer(0, 0);
  const start = epoch();
  const rise = time(subset.nextRise('sun', start, observer));
  assert.equal(subset.nextRise('sun', rise, observer, { windowDays: 0.2 }).status, 'always_above');
  const end = subset.nextRise('sun', start, observer, { windowDays: elapsedSeconds(rise, start) / 86400 });
  assert.ok(Math.abs(elapsedSeconds(time(end), rise)) < 1e-4);
});

test('tangency gives no event and a near tangency gives a close pair', () => {
  const observer = new Observer(66.56, 0);
  const start = epoch(6, 20, 12);
  const options: EventOptions = { disc: 'center', refraction: 'none' };
  const altitude = (seconds: number): number =>
    subset.eventAltitude('sun', shift(start, seconds), observer, options).center;
  let [low, high] = [40000, 47000];
  for (let i = 0; i < 65; i++) {
    const [a, b] = [(2 * low + high) / 3, (low + 2 * high) / 3];
    if (altitude(a) < altitude(b)) high = b;
    else low = a;
  }
  const tangent = altitude((low + high) / 2);
  const touching = subset.nextRise('sun', start, observer, { ...options, horizonDegrees: tangent });
  assert.deepEqual([touching.status, 'reason' in touching && touching.reason], ['no_event', 'tangency']);
  const near = { ...options, horizonDegrees: tangent + 0.001 };
  const gap = elapsedSeconds(time(subset.nextRise('sun', start, observer, near)), time(subset.nextSet('sun', start, observer, near)));
  assert.ok(0 < gap && gap < 600);
});

test('the predicted solar series equals the full scan', () => {
  const start = Instant.fromCalendar(2025, 6, 15);
  const cases: [number, number, EventOptions][] = [
    [0, 0, {}], [45, 0, {}], [60, 175, {}], [-45, -175, { disc: 'center', refraction: 'none' }],
    [64.1466, -21.9426, {}], [-78.4645, 106.8375, {}], [45, 0, { horizonDegrees: 20 }],
    [45, 0, { rotationRadiansPerSecond: 0 }],
  ];
  for (const [latitude, longitude, options] of cases) {
    const observer = new Observer(latitude, longitude);
    const fast = subset.riseSetSeries('sun', start, 9, observer, options);
    const scan = subset.riseSetSeries('sun', start, 9, observer, { ...options, searchStrategy: 'scan' });
    assert.equal(fast.length, 9);
    fast.forEach((day, index) => {
      for (const kind of ['rise', 'set'] as const) {
        const [a, b] = [day[kind], scan[index]![kind]];
        assert.equal(a.status, b.status);
        if (a.status === 'event') assert.ok(Math.abs(elapsedSeconds(a.time, time(b))) <= 1e-6);
        else assert.deepEqual(a, b);
      }
    });
  }
});

test('some lunar days have no rise, and series days equal single searches', () => {
  const observer = new Observer(45, 0);
  const days = subset.riseSetSeries('moon', epoch(3, 1), 31, observer, { deltaT: new ConstantDeltaT(69) });
  const missing = days.filter((day) => day.rise.status === 'no_event');
  assert.ok(missing.length > 0);
  for (const day of missing) assert.equal(day.set.status, 'event');
  assert.deepEqual(days[0]!.rise, subset.nextRise('moon', days[0]!.start, observer));
});

test('invalid controls and uncovered windows fail', () => {
  const observer = new Observer(0, 0);
  const bad: Record<string, unknown>[] = [{ pressureHpa: -1 }, { temperatureC: NaN }, { disc: 'bad' },
    { refraction: 'standard' }, { scanStepSeconds: 7200 }, { horizonDip: 1 }, { bogus: 1 }, { windowDays: 0 }];
  for (const query of bad) {
    assert.throws(() => subset.nextRise('sun', epoch(), observer, query as EventOptions), EventError, JSON.stringify(query));
  }
  assert.throws(() => new Observer(91, 0), EventError);
  assert.throws(() => subset.nextRise('sun', epoch(), observer, { rotationRadiansPerSecond: 90 }), /speed of light/);
  assert.throws(() => subset.nextRise('mars' as 'sun', epoch(), observer), EventError);
  const outside = Instant.fromCalendar(1980, 1, 1);
  for (const call of [
    () => subset.state(399, 399, outside), () => subset.position('mean_node', outside), () => subset.positions([], outside),
    () => subset.nextRise('sun', outside, observer), () => subset.eventAltitude('sun', outside, observer),
    () => subset.riseSetSeries('sun', outside, 1, observer),
    () => subset.nextRise('sun', Instant.fromCalendar(2029, 12, 31), observer, { windowDays: 2 }),
  ]) assert.throws(call, SPKCoverageError);
});
