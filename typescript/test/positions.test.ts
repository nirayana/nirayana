// SPDX-License-Identifier: MIT
// Structural invariants; the shared vectors supply the accuracy checks.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  Ayanamsa, ConstantDeltaT, Instant, JulianDate, PositionError, Sidereal, SPKPathError,
  type AyanamsaName, type Body, type PositionQuery,
} from 'nirayana';
import { unit } from '../dist/positions.js';
import { separation, shift, subset } from './fixtures.ts';

const instant = new Instant(2451545.0, new ConstantDeltaT(64));
const BODIES: Body[] = ['sun', 'moon', 'mercury', 'venus', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto',
  'mean_node', 'true_node'];

test('each correction switch changes the result', () => {
  const apparent = subset.position('mercury', instant);
  for (const option of ['lightTime', 'solarDeflection', 'aberration', 'precessionNutation'] as const) {
    const isolated = subset.position('mercury', instant, { [option]: false });
    assert.notEqual(isolated.longitude, apparent.longitude, option);
    if (option !== 'lightTime') assert.equal(isolated.distance, apparent.distance);
  }
});

test('frame bypass, self origin and planet centers', () => {
  assert.deepEqual(
    subset.position('moon', instant, { equinox: 'mean_of_date', precessionNutation: false }),
    subset.position('moon', instant, { equinox: 'true_of_date', precessionNutation: false }));
  assert.deepEqual(Object.values(subset.position('sun', instant, { origin: 'heliocentric' })), [0, 0, 0, 0, 0, 0]);
  assert.deepEqual(subset.position('sun', instant, { solarDeflection: false }), subset.position('sun', instant));
  assert.ok(subset.position('venus', instant, { planetReference: 'center' }).distance > 0);
  assert.throws(() => subset.position('mars', instant, { planetReference: 'center' }), SPKPathError);
});

test('lunar nodes are geometric and geocentric', () => {
  for (const node of ['mean_node', 'true_node'] as const) {
    const value = subset.position(node, instant);
    assert.deepEqual(value, subset.position(node, instant, { lightTime: false, aberration: false, solarDeflection: false }));
    assert.deepEqual([value.latitude, value.distance, value.latitudeSpeed, value.distanceSpeed], [0, 0, 0, 0]);
    assert.throws(() => subset.position(node, instant, { origin: 'heliocentric' }), PositionError);
  }
});

test('batch, series and scalar calls agree exactly in both sidereal conventions', () => {
  const definition = new Ayanamsa('lahiri', { anchorMode: 'reference_j2000' });
  const instants = [0, 100, 200].map((day) => new Instant(2451545 + day, new ConstantDeltaT(64)));
  for (const convention of ['mean_equinox', 'apparent'] as const) {
    const zodiac = new Sidereal(definition, convention);
    const equinox = convention === 'apparent' ? 'true_of_date' : 'mean_of_date';
    for (const at of instants) {
      const batch = subset.positions(BODIES, at, { zodiac });
      BODIES.forEach((body, index) => {
        const value = batch[index]!;
        assert.deepEqual(value, subset.position(body, at, { zodiac }));
        const source = subset.position(body, at, { equinox });
        assert.ok(Math.abs(separation(source.longitude - value.longitude, definition.degrees(at))) < 1e-12);
        const [left, right] = [-60, 60].map((dt) => subset.position(body, shift(at, dt), { zodiac }).longitude);
        assert.equal(value.longitudeSpeed, separation(right!, left!) / (120 / 86400));
      });
    }
    assert.deepEqual(subset.positionSeries('moon', instants, { zodiac }),
      instants.map((at) => subset.position('moon', at, { zodiac })));
  }
});

test('named ayanamsas keep a supplied anchor and need one by default', () => {
  const epoch = new JulianDate(2451545, 6);
  for (const name of ['lahiri', 'krishnamurti', 'raman', 'fagan_bradley', 'yukteshwar'] as AyanamsaName[]) {
    assert.throws(() => new Ayanamsa(name), PositionError);
    assert.equal(new Ayanamsa(name, { epoch, epochDegrees: 23 }).degrees(new Instant(epoch, new ConstantDeltaT(0))), 23);
  }
  assert.equal(new Ayanamsa('tropical').degrees(instant), 0);
  assert.throws(() => new Ayanamsa('other' as AyanamsaName), PositionError);
});

test('invalid options fail with a typed error', () => {
  const bad: Record<string, unknown>[] = [
    { frame: 'other' }, { origin: 'other' }, { equinox: 'other' }, { planetReference: 'other' }, { lightTime: 1 },
    { speedStepSeconds: 0 }, { speedStepSeconds: Infinity }, { speedStepSeconds: 1e-300 },
    { lightTimeToleranceSeconds: NaN }, { lightTimeMaxIterations: 0 }, { deflectionLimiter: -1 }, { bogus: 1 },
    { zodiac: 'other' },
  ];
  for (const query of bad) {
    assert.throws(() => subset.position('moon', instant, query as PositionQuery), PositionError, JSON.stringify(query));
  }
  assert.throws(() => subset.position('earth' as Body, instant), PositionError);
  assert.throws(() => subset.position('pluto', instant, { lightTimeMaxIterations: 1 }), /converge/);
});

test('undefined directions and dates outside the kernel fail with a reason', () => {
  assert.throws(() => unit([0, 0, 0]), PositionError);
  assert.throws(() => unit([Infinity, 0, 0]), PositionError);
  assert.throws(() => subset.position('sun', Instant.fromCalendar(1980, 1, 1)),
    /supported range: 1990-01-01.*through 2030-01-01/);
});
