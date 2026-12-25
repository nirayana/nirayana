// SPDX-License-Identifier: MIT
// Input that cannot be honoured must fail; it may never be dropped or yield an empty result.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import {
  AngleError, ConstantDeltaT, EclipseError, EventError, Instant, NirayanaError, Observer, PositionError, SPK, TimeError,
  type AnglesQuery, type Body, type EclipseQuery, type EventQuery, type PositionQuery,
} from 'nirayana';
import { ROOT, subset } from './fixtures.ts';

const at = new Instant(2460409.25, new ConstantDeltaT(69));
const later = new Instant(2460420.25, new ConstantDeltaT(69));
/** No eclipse falls between `later` and this. */
const quiet = new Instant(2460425.25, new ConstantDeltaT(69));
const site = new Observer(28.6, 77.2, 200);
const wrong = (value: unknown): never => value as never;

test('options reach every entry point as plain objects or not at all', () => {
  class Getter implements PositionQuery {
    get origin(): 'heliocentric' { return 'heliocentric'; }
  }
  const inherited = Object.create({ origin: 'heliocentric' }) as PositionQuery;
  for (const query of [new Getter(), inherited, new Map([['origin', 'heliocentric']]), ['origin'], null, 5, 'origin']) {
    const entries: [() => unknown, new (message: string) => Error][] = [
      [() => subset.position('mars', at, wrong(query)), PositionError],
      [() => subset.positionSeries('mars', [at], wrong(query)), PositionError],
      [() => subset.angles(at, wrong(query)), AngleError],
      [() => subset.siderealTime(at, wrong(query)), AngleError],
      [() => subset.nextRise('sun', at, site, wrong(query)), EventError],
      [() => subset.riseSetSeries('sun', at, 1, site, wrong(query)), EventError],
      [() => subset.eventAltitude('sun', at, site, wrong(query)), EventError],
      [() => subset.eclipses(at, later, wrong(query)), EclipseError],
      [() => subset.nextLunarEclipse(at, wrong(query)), EclipseError],
      [() => Instant.fromCalendar(2000, 1, 1, 0, wrong(query)), TimeError],
    ];
    for (const [call, expected] of entries) assert.throws(call, expected);
  }
  const bare = Object.assign(Object.create(null), { origin: 'heliocentric' }) as PositionQuery;
  assert.deepEqual(subset.position('mars', at, bare), subset.position('mars', at, { origin: 'heliocentric' }));
  assert.deepEqual(subset.position('mars', at, { origin: undefined }), subset.position('mars', at));
});

test('queries meant for another method neither compile nor pass', () => {
  const eclipse: EclipseQuery = { body: 'lunar' };
  // @ts-expect-error the method already names the body
  assert.throws(() => subset.nextSolarEclipse(at, eclipse), EclipseError);
  assert.throws(() => subset.nextSolarEclipse(at, { body: undefined }), EclipseError);
  const window: EventQuery = { windowDays: 2 };
  // @ts-expect-error a series has fixed one-day windows
  assert.throws(() => subset.riseSetSeries('sun', at, 1, site, window), EventError);
  // @ts-expect-error angles take no elevation
  assert.throws(() => subset.angles(at, site), AngleError);
  // @ts-expect-error only a validated Observer is accepted
  assert.throws(() => subset.nextRise('sun', at, { latitude: 1, longitude: 2, elevationM: 0 }), EventError);
});

test('any iterable of bodies or instants is read once and in full', () => {
  const bodies: Body[] = ['mars', 'sun'];
  const expected = subset.positions(bodies, at);
  assert.deepEqual(subset.positions(bodies.values(), at), expected);
  assert.deepEqual(subset.positions(new Set(bodies), at), expected);
  const query: AnglesQuery = { latitude: 10, longitude: 20 };
  assert.deepEqual(subset.angleSeries([at, later].values(), query), [at, later].map((time) => subset.angles(time, query)));
  assert.throws(() => subset.positionSeries('mars', wrong(at)), TypeError);
  assert.throws(() => subset.angleSeries(wrong(at), query), TypeError);
});

test('bodies and clock models of the wrong type raise typed errors', () => {
  for (const body of [['mars'], new String('mars'), 4n, null, undefined, 'constructor', '__proto__']) {
    assert.throws(() => subset.position(wrong(body), at), PositionError);
    assert.throws(() => subset.nextRise(wrong(body), at, site), EventError);
  }
  for (const deltaT of [null, 64, {}]) {
    assert.throws(() => new Instant(2451545, wrong(deltaT)), TimeError);
    assert.throws(() => Instant.fromTt(2451545, wrong(deltaT)), TimeError);
    assert.throws(() => subset.nextRise('sun', at, site, { deltaT: wrong(deltaT) }), TimeError);
    assert.throws(() => subset.nextSolarEclipse(at, { deltaT: wrong(deltaT) }), TimeError);
    // No day, no eclipse in the window, and an empty window: none may return [] for a bad model.
    for (const days of [0, 1]) {
      assert.throws(() => subset.riseSetSeries('sun', at, days, site, { deltaT: wrong(deltaT) }), TimeError);
    }
    for (const end of [later, quiet]) {
      assert.deepEqual(subset.eclipses(later, end), []);
      assert.throws(() => subset.eclipses(later, end, { deltaT: wrong(deltaT) }), TimeError);
    }
  }
});

test('segments are matched by value, as in Python', () => {
  const copy = new SPK(readFileSync(join(ROOT, 'tests/data/de440-test.bsp')));
  const segment = subset.kernel.segments[0]!;
  assert.deepEqual(copy.segmentState(segment, 0), subset.kernel.segmentState(segment, 0));
  assert.throws(() => copy.segmentState({ ...segment, target: 77 }, 0), NirayanaError);
});
