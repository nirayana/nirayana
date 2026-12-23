// SPDX-License-Identifier: MIT
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  AngleError, Ayanamsa, angles, angleSeries, ConstantDeltaT, DefaultDeltaT, Instant, PolarLocationError,
  TimeError, UndefinedAscendantError,
} from 'nirayana';
import { separation, subset } from './fixtures.ts';

const RADIANS = Math.PI / 180;

test('the ascendant is on the rising horizon and the midheaven on the upper meridian', () => {
  for (const year of [1850, 2000, 2145]) {
    const at = Instant.fromCalendar(year, 6, 21, 0, { deltaT: new ConstantDeltaT(64) });
    const epsilon = at.earthOrientation().trueObliquity * RADIANS;
    for (const latitude of [0, 27.15, -33.9, 66.56, -66.56, 85, -89]) {
      for (let theta = 0; theta < 360; theta += 45) {
        const value = at.angles({ latitude, longitude: theta - at.siderealTime() * 15 });
        const lambda = value.ascendant * RADIANS;
        const rightAscension = Math.atan2(Math.sin(lambda) * Math.cos(epsilon), Math.cos(lambda));
        const declination = Math.asin(Math.sin(lambda) * Math.sin(epsilon));
        const hourAngle = value.armc * RADIANS - rightAscension;
        const phi = latitude * RADIANS;
        const sineAltitude = Math.sin(phi) * Math.sin(declination)
          + Math.cos(phi) * Math.cos(declination) * Math.cos(hourAngle);
        assert.ok(Math.abs(sineAltitude) < 2e-14);
        assert.ok(Math.sin(hourAngle) < 0, 'the point must be east of the meridian');
        const mc = value.mc * RADIANS;
        const mcRightAscension = Math.atan2(Math.sin(mc) * Math.cos(epsilon), Math.cos(mc)) / RADIANS;
        assert.ok(Math.abs(separation(mcRightAscension, value.armc)) < 1e-12);
        const first = 30 * Math.floor(value.ascendant / 30);
        assert.deepEqual([...value.wholeSignCusps], Array.from({ length: 12 }, (_, i) => (first + 30 * i) % 360));
      }
    }
  }
});

test('poles and horizon tangencies raise typed errors', () => {
  const at = new Instant(2451545.0, new ConstantDeltaT(64));
  for (const latitude of [-90, 90]) assert.throws(() => at.angles({ latitude, longitude: 0 }), PolarLocationError);
  const epsilon = at.earthOrientation().trueObliquity;
  for (const sign of [-1, 1]) {
    const theta = sign > 0 ? 270 : 90;
    assert.throws(() => at.angles({ latitude: sign * (90 - epsilon), longitude: theta - at.siderealTime() * 15 }),
      UndefinedAscendantError);
  }
});

test('series, methods and functions agree, and longitude is periodic', () => {
  const zodiac = new Ayanamsa('lahiri', { anchorMode: 'reference_j2000' });
  const instants = Array.from({ length: 20 }, (_, i) => new Instant(2451545 + i / 24, new ConstantDeltaT(64)));
  const query = { latitude: -85, longitude: 151.2, zodiac };
  const values = angleSeries(instants, query);
  assert.deepEqual(values, instants.map((at) => at.angles(query)));
  assert.deepEqual(values, subset.angleSeries(instants, query));
  assert.deepEqual(values[0], subset.angles(instants[0]!, query));
  assert.deepEqual(angles(instants[0]!, { latitude: 45, longitude: 400 }), angles(instants[0]!, { latitude: 45, longitude: 40 }));
  assert.equal(subset.siderealTime(instants[0]!), instants[0]!.siderealTime());
  const { nutationLongitude } = instants[0]!.earthOrientation();
  const tropical = instants[0]!.angles({ latitude: -85, longitude: 151.2 });
  assert.ok(Math.abs(separation(tropical.ascendant - values[0]!.ascendant,
    zodiac.degrees(instants[0]!) + nutationLongitude)) < 1e-12);
});

test('earth orientation is consistent with itself and with sidereal time', () => {
  for (const year of [1700, 2000, 2300]) {
    const at = Instant.fromCalendar(year, 3, 1, 6);
    const { meanObliquity, trueObliquity, nutationLongitude, nutationObliquity } = at.earthOrientation();
    assert.ok(Math.abs(trueObliquity - meanObliquity - nutationObliquity) < 1e-13);
    // The equation of the equinoxes is the nutation's projection, bar terms under 0.003 arcseconds.
    const equinoxes = separation(at.siderealTime(), at.siderealTime({ kind: 'mean' }), 24) * 15;
    assert.ok(Math.abs(equinoxes - nutationLongitude * Math.cos(trueObliquity * RADIANS)) < 0.003 / 3600);
  }
});

test('misspelled options fail instead of being ignored', () => {
  const at = new Instant(2451545.0);
  assert.throws(() => at.angles({ latitude: 0, longitude: 0, zodiak: 'tropical' } as never), AngleError);
  assert.throws(() => subset.angleSeries([at], { latitude: 0, longitude: 0, lon: 1 } as never), AngleError);
  assert.throws(() => at.siderealTime({ lon: 15 } as never), AngleError);
  assert.throws(() => Instant.fromCalendar(2000, 1, 1, 0, { deltat: new ConstantDeltaT(0) } as never), TimeError);
  assert.throws(() => new DefaultDeltaT({ join: 'published_unshifted' } as never), TimeError);
});

test('invalid locations fail', () => {
  const at = new Instant(2451545.0);
  for (const fields of [{ latitude: 91 }, { latitude: NaN }, { latitude: true }, { longitude: Infinity }]) {
    assert.throws(() => angles(at, { latitude: 0, longitude: 0, ...fields } as never), AngleError);
  }
  assert.throws(() => at.siderealTime({ kind: 'other' as never }), AngleError);
});
