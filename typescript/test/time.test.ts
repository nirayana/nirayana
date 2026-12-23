// SPDX-License-Identifier: MIT
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { CalendarDate, ConstantDeltaT, DefaultDeltaT, Instant, JulianDate, TimeError } from 'nirayana';

const date = (year: number, month = 1, day = 1): JulianDate => new CalendarDate(year, month, day).toJulianDate();

test('constant override keeps split precision', () => {
  const ut = new CalendarDate(2000, 1, 1, 12.123456789).toJulianDate();
  const instant = new Instant(ut, new ConstantDeltaT(100.0));
  assert.equal(instant.ut, ut);
  assert.equal(instant.deltaTSeconds, 100.0);
  assert.ok(Math.abs((instant.tt.hour - ut.hour) * 3600.0 - 100.0) < 1e-10);
  assert.deepEqual(instant.tdb, instant.tt.addingSeconds(instant.tdbMinusTtSeconds));
  assert.ok(Math.abs(instant.tdbMinusTtSeconds) > 0 && Math.abs(instant.tdbMinusTtSeconds) < 0.002);
  assert.throws(() => { (instant as { deltaTSeconds: number }).deltaTSeconds = 0; }, TypeError);
});

test('calendar and scalar instants agree', () => {
  const deltaT = new ConstantDeltaT(0);
  const direct = Instant.fromCalendar(2000, 1, 1, 12.0, { deltaT });
  assert.deepEqual(direct, new Instant(direct.ut.value, deltaT));
});

test('delta T regimes are explicit', () => {
  const model = new DefaultDeltaT();
  assert.equal(model.regime(date(-1000)), 'ancient_extrapolation');
  assert.equal(model.regime(date(1800)), 'historical_spline');
  assert.equal(model.regime(date(2000)), 'observed');
  assert.equal(model.regime(date(2200)), 'future_extrapolation');
});

test('matched extrapolation is continuous at both endpoints', () => {
  const model = new DefaultDeltaT();
  for (const endpoint of [date(-720), date(2026, 4, 1)]) {
    for (const step of [-1, 1]) {
      assert.ok(Math.abs(model.seconds(endpoint.addingSeconds(step)) - model.seconds(endpoint)) < 0.001);
    }
  }
});

test('extrapolation choice and observation handoff take effect', () => {
  const standard = new DefaultDeltaT();
  const raw = new DefaultDeltaT({ extrapolationJoin: 'published_unshifted' });
  assert.notEqual(standard.seconds(date(2200)), raw.seconds(date(2200)));
  const later = new DefaultDeltaT({ observationStart: date(2010) });
  assert.equal(later.regime(date(2000)), 'historical_spline');
  assert.throws(() => new DefaultDeltaT({ observationStart: date(2020) }), TimeError);
  assert.throws(() => new DefaultDeltaT({ extrapolationJoin: 'unknown' as 'match_endpoint' }), TimeError);
  const first = date(1973, 2, 1);
  const before = new JulianDate(first.dayNumber - 1, 23.999999999999996);
  assert.equal(before.value, first.value);
  assert.equal(standard.regime(before), 'historical_spline');
  assert.equal(standard.regime(first), 'observed');
});

test('fromTt preserves the supplied split TT', () => {
  for (const year of [1700, 1990, 2024, 2100]) {
    const tt = new CalendarDate(year, 6, 1, 7.123456789).toJulianDate();
    const instant = Instant.fromTt(tt);
    assert.ok(instant instanceof Instant);
    assert.equal(instant.tt, tt);
    const forward = new Instant(instant.ut).tt;
    assert.ok(Math.abs((forward.dayNumber - tt.dayNumber) * 86400 + (forward.hour - tt.hour) * 3600) < 2e-6);
  }
});

test('non-finite models fail', () => {
  assert.throws(() => new ConstantDeltaT(Infinity), TimeError);
  assert.throws(() => new Instant(date(2000), { seconds: () => NaN }), TimeError);
});
