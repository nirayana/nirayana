// SPDX-License-Identifier: MIT
// Evaluate shared vector rows with the rules of tools/validate_vectors.py and
// the comparison profiles of tools/release_gate.py. No tolerance originates here.
import {
  AngleError, angles, Ayanamsa, CalendarDate, ConstantDeltaT, defaultEclipseOptions, DefaultDeltaT, Instant,
  JulianDate, Observer, PolarLocationError, PositionError, Sidereal, siderealTime, UndefinedAscendantError,
  type AyanamsaName, type AyanamsaOptions, type Body, type CalendarSystem, type DeltaTModel, type EclipseOptions,
  type Ephemeris, type EventBody, type EventOptions, type Position, type PositionOptions, type Zodiac,
} from 'nirayana';
import { separation } from './fixtures.ts';

// Rows are untyped JSON; every field is checked or passed to a validating constructor.
type Json = any; // eslint-disable-line @typescript-eslint/no-explicit-any
export interface Row {
  readonly id: string;
  readonly fn: string;
  readonly input: Record<string, Json>;
  readonly expect: Record<string, Json>;
  readonly conventions: Record<string, Json>;
  readonly validation_set?: string;
}

export interface Measurement {
  readonly fn: string;
  readonly unit: string;
  readonly id: string;
  readonly error: number;
  readonly tolerance: number;
  readonly informational?: boolean;
}

export const INDEPENDENT = new Set(['calendar', 'delta_t', 'time', 'angles', 'sidereal_time', 'ayanamsa']);

function finite(value: unknown, name: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) throw new Error(`${name} must be a finite number`);
  return value;
}

function onlyKeys(value: object, allowed: readonly string[], what: string): void {
  const extra = Object.keys(value).filter((key) => !allowed.includes(key));
  if (extra.length > 0) throw new Error(`unsupported ${what}: ${extra.join(', ')}`);
}

function expected(row: Row, allowed: readonly string[]): Record<string, Json> {
  onlyKeys(row.expect, allowed, `${row.fn} expected field`);
  if (Object.keys(row.expect).length === 0) throw new Error('empty expectation');
  return row.expect;
}

export function julianDate(raw: Json): JulianDate {
  if (typeof raw === 'object' && raw !== null) return new JulianDate(raw.day_number, raw.hour);
  return JulianDate.fromValue(finite(raw, 'Julian day'));
}

function deltaTModel(row: Row): DeltaTModel {
  const { conventions, input } = row;
  const selectors: Json[] = ['delta_t_model', 'model'].filter((key) => key in conventions).map((key) => conventions[key]);
  if ('delta_t_seconds' in input) selectors.push({ kind: 'constant', seconds: input['delta_t_seconds'] });
  if (selectors.length > 1) throw new Error('multiple delta T model selectors');
  const selected = selectors[0] ?? 'default';
  const model = selected === 'default' ? { kind: 'default' } : selected;
  if (typeof model !== 'object') throw new Error('conventions.model is reserved for a delta T model');
  if (model.kind === 'constant') {
    onlyKeys(model, ['kind', 'seconds'], 'delta T option');
    return new ConstantDeltaT(finite(model.seconds, 'constant delta T'));
  }
  if (model.kind !== 'default') throw new Error(`unsupported delta T model kind ${model.kind}`);
  onlyKeys(model, ['kind', 'extrapolation_join', 'observation_start'], 'delta T option');
  return new DefaultDeltaT({
    extrapolationJoin: model.extrapolation_join,
    ...('observation_start' in model && { observationStart: julianDate(model.observation_start) }),
  });
}

function rowInstant(row: Row): Instant {
  return new Instant(julianDate(row.input['ut_jd']), deltaTModel(row));
}

function camelCase(name: string): string {
  return name.replace(/_([a-z])/g, (_, letter: string) => letter.toUpperCase());
}

/** Rename snake_case controls; the library itself rejects unknown names. */
function controls(row: Row, metadata: readonly string[]): Record<string, Json> {
  return Object.fromEntries(Object.entries(row.conventions)
    .filter(([key]) => !metadata.includes(key))
    .map(([key, value]) => [camelCase(key), value]));
}

function zodiac(raw: Json): Zodiac {
  if (raw === undefined || raw.kind === 'tropical') return 'tropical';
  onlyKeys(raw, ['kind', 'ayanamsa', 'epoch_jd', 'epoch_degrees', 'include_nutation', 'anchor_mode', 'convention'], 'zodiac');
  return new Sidereal(ayanamsa(raw.ayanamsa, raw, raw.include_nutation), raw.convention);
}

function ayanamsa(name: AyanamsaName, raw: Json, includeNutation: boolean | undefined): Ayanamsa {
  const options: AyanamsaOptions = {
    ...('epoch_jd' in raw && { epoch: julianDate(raw.epoch_jd) }),
    epochDegrees: raw.epoch_degrees,
    includeNutation,
    anchorMode: raw.anchor_mode,
  } as AyanamsaOptions;
  return new Ayanamsa(name, options);
}

function dateDifference(a: JulianDate, b: JulianDate): number {
  return Math.abs((a.dayNumber - b.dayNumber) * 86400.0 + (a.hour - b.hour) * 3600.0);
}

function calendar(row: Row): Measurement[] {
  const { input, expect } = row;
  const system = row.conventions['calendar'] as CalendarSystem;
  let date: CalendarDate;
  let matches: boolean;
  if (input['direction'] === 'to_jd') {
    date = new CalendarDate(input['year'], input['month'], input['day'], input['hour'], system);
    const actual = date.toJulianDate();
    const target = julianDate(expect['jd']);
    matches = typeof expect['jd'] === 'object'
      ? actual.dayNumber === target.dayNumber && actual.hour === target.hour : actual.value === target.value;
  } else if (input['direction'] === 'from_jd') {
    date = julianDate(input['jd']).toCalendar(system);
    matches = (['year', 'month', 'day', 'hour'] as const).every((key) => date[key] === expect[key]);
  } else {
    throw new Error('calendar direction must be to_jd or from_jd');
  }
  if ('weekday' in expect) matches &&= date.dayOfWeek === expect['weekday'];
  return [{ fn: 'calendar', unit: 'field mismatch', id: row.id, error: Number(!matches), tolerance: 0 }];
}

function deltaT(row: Row): Measurement[] {
  const target = finite(expected(row, ['seconds'])['seconds'], 'expected delta T');
  const error = Math.abs(deltaTModel(row).seconds(julianDate(row.input['ut_jd'])) - target);
  return [{ fn: 'delta_t', unit: 's', id: row.id, error, tolerance: row.conventions['absolute_tolerance_seconds'] }];
}

function ayanamsaRow(row: Row): Measurement[] {
  const target = finite(expected(row, ['degrees'])['degrees'], 'expected ayanamsa');
  const definition = ayanamsa(row.input['name'], row.input, row.conventions['include_nutation']);
  const error = Math.abs(separation(definition.degrees(rowInstant(row)), target)) * 3600.0;
  return [{ fn: 'ayanamsa', unit: 'arcsec', id: row.id, error, tolerance: row.conventions['absolute_tolerance_arcsec'] ?? 0.1 }];
}

function siderealTimeRow(row: Row): Measurement[] {
  const target = finite(expected(row, ['hours'])['hours'], 'expected hours');
  onlyKeys(row.conventions, ['delta_t_model', 'iau', 'absolute_tolerance_seconds'], 'sidereal time convention');
  if ((row.conventions['iau'] ?? '2006/2000A') !== '2006/2000A') throw new Error('unsupported IAU model');
  const hours = siderealTime(rowInstant(row), { kind: row.input['kind'], longitude: row.input['longitude'] });
  return [{ fn: 'sidereal_time', unit: 's', id: row.id, error: Math.abs(separation(hours, target, 24)) * 3600.0,
    tolerance: row.conventions['absolute_tolerance_seconds'] ?? 0.01 }];
}

function anglesRow(row: Row): Measurement[] {
  const expect = expected(row, ['ascendant', 'mc', 'armc', 'whole_sign_cusps', 'error']);
  const { conventions, input } = row;
  onlyKeys(conventions, ['delta_t_model', 'obliquity', 'sidereal_time', 'iau', 'absolute_tolerance_arcsec'], 'angle convention');
  if ((conventions['obliquity'] ?? 'true') !== 'true' || (conventions['sidereal_time'] ?? 'GAST') !== 'GAST'
      || (conventions['iau'] ?? '2006/2000A') !== '2006/2000A') {
    throw new Error('angles require true obliquity and IAU 2006/2000A GAST');
  }
  const instant = rowInstant(row);
  const evaluate = () => angles(instant,
    { latitude: input['latitude'], longitude: input['longitude'], zodiac: zodiac(input['zodiac']) });
  if ('error' in expect) {
    if (!['polar_location', 'undefined_ascendant', 'invalid_input'].includes(expect['error'])) throw new Error('invalid error');
    let status: string | undefined;
    try {
      evaluate();
    } catch (error) {
      if (error instanceof PolarLocationError) status = 'polar_location';
      else if (error instanceof UndefinedAscendantError) status = 'undefined_ascendant';
      else if (error instanceof AngleError || error instanceof PositionError) status = 'invalid_input';
      else throw error;
    }
    return [{ fn: 'angles', unit: 'status', id: row.id, error: Number(status !== expect['error']), tolerance: 0 }];
  }
  const result = evaluate();
  const tolerance = conventions['absolute_tolerance_arcsec'] ?? 0.5;
  const items: Measurement[] = (['ascendant', 'mc', 'armc'] as const).map((field) => ({
    fn: 'angles', unit: `arcsec (${field})`, id: `${row.id}.${field}`, tolerance,
    error: Math.abs(separation(result[field], finite(expect[field], field))) * 3600.0,
  }));
  if ('whole_sign_cusps' in expect) {
    const cusps = expect['whole_sign_cusps'] as number[];
    if (cusps.length !== 12) throw new Error('whole_sign_cusps must have length 12');
    cusps.forEach((target, index) => {
      if (!(0 <= target && target < 360 && target % 30 === 0)) throw new Error('cusps must be exact sign boundaries');
      items.push({ fn: 'angles', unit: 'arcsec (cusp)', id: `${row.id}.cusp-${index + 1}`, tolerance: 0,
        error: Math.abs(separation(result.wholeSignCusps[index]!, target)) * 3600.0 });
    });
  }
  return items;
}

const POSITION_FIELDS: Readonly<Record<string, keyof Position>> = {
  longitude: 'longitude', latitude: 'latitude', distance: 'distance',
  longitude_speed: 'longitudeSpeed', latitude_speed: 'latitudeSpeed', distance_speed: 'distanceSpeed',
};

function position(row: Row, ephemeris: Ephemeris): Measurement[] {
  const names = Object.keys(POSITION_FIELDS);
  const expect = expected(row, names);
  const body = row.input['body'] as Body;
  const instant = rowInstant(row);
  const tolerances: Record<string, number> = row.conventions['absolute_tolerances'] ?? {};
  onlyKeys(tolerances, names, 'position tolerance');
  const year = instant.ut.decimalYear();
  const angular = (1900 <= year && year < 2101 ? 0.05 : 0.5) / 3600.0;
  const node = body === 'mean_node' ? 0.5 / 3600.0 : body === 'true_node' ? 1.0 / 3600.0 : undefined;
  const defaults: Record<string, number> = { longitude: node ?? angular, latitude: angular, longitude_speed: 1e-5 };
  const options = controls(row, ['delta_t_model', 'absolute_tolerances']) as PositionOptions;
  const result = ephemeris.position(body, instant, { ...options, zodiac: zodiac(row.input['zodiac']) });
  return Object.entries(expect).map(([field, raw]) => {
    const target = finite(raw, field);
    const actual = finite(result[POSITION_FIELDS[field]!], `actual ${field}`);
    const unit = (field.startsWith('distance') ? 'au' : 'deg') + (field.endsWith('_speed') ? '/day' : '');
    return {
      fn: 'position', unit: `${unit} (${field})`, id: `${row.id}.${field}`,
      error: Math.abs(field === 'longitude' ? separation(actual, target) : actual - target),
      tolerance: finite(tolerances[field] ?? defaults[field], `explicit ${field} tolerance`),
      informational: row.validation_set === 'reference_jpl' && field.endsWith('_speed'),
    };
  });
}

function spk(row: Row, ephemeris: Ephemeris): Measurement[] {
  const { target, center, tdb_seconds } = row.input;
  const state = ephemeris.kernel.state(target, center, tdb_seconds);
  const component = row.expect['component'] as number;
  let actual = [...state.position, ...state.velocity][component - 1]! / row.conventions['astronomical_unit_km'];
  if (component > 3) actual *= 86400.0;
  return [{ fn: 'spk', unit: row.conventions['units'], id: row.id,
    error: Math.abs(actual - finite(row.expect['value'], 'value')), tolerance: row.conventions['tolerance'] }];
}

function event(row: Row, ephemeris: Ephemeris): Measurement[] {
  const { input, conventions, fn } = row;
  const { status, reason, ut_jd } = expected(row, ['status', 'ut_jd', 'reason']);
  if ((status === 'event') !== (ut_jd !== undefined) || (status === 'no_event') !== (reason !== undefined)) {
    throw new Error('event status requires exactly its time or no_event reason');
  }
  const deltaT = deltaTModel(row);
  const after = new Instant(julianDate(input['after_ut_jd']), deltaT);
  const observer = new Observer(input['latitude'], input['longitude'], input['elevation_m']);
  const options = controls(row, ['delta_t_model', 'absolute_tolerance_seconds', 'absolute_tolerance_arcsec']) as EventOptions;
  const body = input['body'] as EventBody;
  const query = { ...options, windowDays: input['window_days'], deltaT };
  const result = fn === 'rise' ? ephemeris.nextRise(body, after, observer, query) : ephemeris.nextSet(body, after, observer, query);
  const items: Measurement[] = [{ fn, unit: 'status', id: `${row.id}.status`, error: Number(result.status !== status), tolerance: 0 }];
  if (status === 'no_event') {
    const actual = result.status === 'no_event' ? result.reason : undefined;
    items.push({ fn, unit: 'reason', id: `${row.id}.reason`, error: Number(actual !== reason), tolerance: 0 });
  }
  if (status === 'event') {
    const target = julianDate(ut_jd);
    const elapsed = (target.dayNumber - after.ut.dayNumber) * 86400 + (target.hour - after.ut.hour) * 3600;
    if (!(0 < elapsed && elapsed <= input['window_days'] * 86400)) throw new Error('expected event must lie in (start,end]');
    if (Math.abs(observer.latitude) < 60) {
      items.push({ fn, unit: 's', id: `${row.id}.ut_jd`, tolerance: conventions['absolute_tolerance_seconds'] ?? 2.0,
        error: result.status === 'event' ? dateDifference(result.time.ut, target) : Infinity });
    } else {
      const { clearance } = ephemeris.eventAltitude(body, new Instant(target, deltaT), observer, options);
      items.push({ fn, unit: 'arcsec (altitude)', id: `${row.id}.altitude`,
        tolerance: conventions['absolute_tolerance_arcsec'] ?? 2.0, error: Math.abs(clearance) * 3600 });
    }
  }
  return items;
}

function eclipse(row: Row, ephemeris: Ephemeris): Measurement[] {
  const { input, conventions, fn, expect } = row;
  onlyKeys(input, ['after_ut_jd', 'end_ut_jd', 'window_days', 'delta_t_seconds'], 'eclipse input field');
  const options: EclipseOptions = {
    ...controls(row, ['delta_t_model', 'absolute_tolerance_seconds', 'shadow_rule']),
    ...('shadow_rule' in conventions && { shadowEnlargement: conventions['shadow_rule'] }),
  };
  onlyKeys(options, Object.keys(defaultEclipseOptions), 'eclipse convention');
  const tolerance = finite(conventions['absolute_tolerance_seconds'] ?? 60, 'absolute_tolerance_seconds');
  const deltaT = deltaTModel(row);
  const after = new Instant(julianDate(input['after_ut_jd']), deltaT);
  const body = fn === 'solar_eclipse' ? 'solar' : 'lunar';
  const items: Measurement[] = [];
  let pairs: [string, ReturnType<Ephemeris['nextSolarEclipse']>, Record<string, Json>][];
  if ('end_ut_jd' in input) {
    const events = expected(row, ['events', 'count'])['events'] as Record<string, Json>[];
    if ((expect['count'] ?? events.length) !== events.length) throw new Error('count must equal events length');
    const end = new Instant(julianDate(input['end_ut_jd']), deltaT);
    const actual = ephemeris.eclipses(after, end, { ...options, body, deltaT });
    items.push({ fn, unit: 'count', id: `${row.id}.count`, error: Math.abs(actual.length - events.length), tolerance: 0 });
    pairs = events.map((target, index) => [String(index), actual[index], target]);
  } else {
    const query = { ...options, deltaT, windowDays: input['window_days'] };
    const actual = body === 'solar' ? ephemeris.nextSolarEclipse(after, query) : ephemeris.nextLunarEclipse(after, query);
    if (expect['status'] === 'no_event') {
      return [{ fn, unit: 'status', id: row.id, error: Number(actual !== undefined), tolerance: 0 }];
    }
    pairs = [['event', actual, expect]];
  }
  const prefix = body === 'solar' ? 'greatest' : 'maximum';
  for (const [suffix, value, target] of pairs) {
    onlyKeys(target, ['kind', 'tt_jd', 'ut_jd', `${prefix}_tt_jd`, `${prefix}_ut_jd`], 'eclipse expected field');
    const fields = Object.keys(target).filter((field) => field !== 'kind');
    if (fields.length === 0 || typeof target['kind'] !== 'string') throw new Error('expected eclipse kind and time are required');
    items.push({ fn, unit: 'type', id: `${row.id}.${suffix}.kind`, error: Number(value?.kind !== target['kind']), tolerance: 0 });
    for (const field of fields) {
      const scale = field.endsWith('tt_jd') ? 'tt' : 'ut';
      items.push({ fn, unit: `s ${scale.toUpperCase()}`, id: `${row.id}.${suffix}.${field}`, tolerance,
        error: value ? dateDifference(value.time[scale], julianDate(target[field])) : Infinity });
    }
  }
  return items;
}

/** Apply the pinned file's documented comparison profile before evaluation. */
function profiled(row: Row, profile: string): Row {
  const conventions = { ...row.conventions };
  if (profile === 'delta_diagnostic') {
    // This file's model string names its oracle, not a selectable model.
    delete conventions['model'];
    conventions['delta_t_model'] = { kind: 'default' };
  }
  if (profile === 'refraction' && (row.fn === 'rise' || row.fn === 'set')
      && (conventions['refraction'] ?? 'bennett') !== 'none') {
    conventions['absolute_tolerance_seconds'] = 10.0;
    conventions['absolute_tolerance_arcsec'] = 60.0;
  }
  return { ...row, conventions };
}

const RUNNERS: Readonly<Record<string, (row: Row, ephemeris: Ephemeris) => Measurement[]>> = {
  calendar, delta_t: deltaT, ayanamsa: ayanamsaRow, sidereal_time: siderealTimeRow, angles: anglesRow,
  position, spk, rise: event, set: event, solar_eclipse: eclipse, lunar_eclipse: eclipse,
};

export function evaluateRow(source: Row, ephemeris: Ephemeris, profile: string): Measurement[] {
  const row = profiled(source, profile);
  const runner = RUNNERS[row.fn];
  if (runner === undefined) throw new Error(`unsupported vector function ${row.fn}`);
  let items = runner(row, ephemeris);
  if (profile === 'delta_diagnostic' || row.validation_set === 'parity') {
    items = items.map((item) => ({ ...item, informational: true }));
  }
  if (profile === 'heliocentric' && row.conventions['origin'] === 'heliocentric') {
    items = items.map((item) => /^deg \((longitude|latitude)\)$/.test(item.unit) ? { ...item, tolerance: 0.7 / 3600 } : item);
  }
  if (profile === 'longitude' && row.id === 'angles-error-longitude') {
    // The rejected 400 degree input stays informational; our normalization is enforced.
    const at = rowInstant(row);
    const { latitude, longitude } = row.input as { latitude: number; longitude: number };
    const query = { latitude, zodiac: zodiac(row.input['zodiac']) };
    const same = JSON.stringify(angles(at, { ...query, longitude })) === JSON.stringify(angles(at, { ...query, longitude: longitude % 360 }));
    items = items.map((item) => ({ ...item, informational: true }));
    items.push({ fn: 'angles', unit: 'normalization status', id: `${row.id}.normalized`, error: Number(!same), tolerance: 0 });
  }
  return items;
}

/** Whether the kernel can cover a row, with the padding used by tools/release_gate.py. */
export function covered(row: Row, ephemeris: Ephemeris): boolean {
  if (INDEPENDENT.has(row.fn)) return true;
  const { input } = row;
  let span: [number, number];
  if (row.fn === 'spk') {
    const jd = 2451545.0 + input['tdb_seconds'] / 86400;
    span = [jd, jd];
  } else if (row.fn === 'position') {
    const middle = rowInstant(row).tdb.value;
    const pad = (row.conventions['speed_step_seconds'] ?? 60) / 86400 + 0.25;
    span = [middle - pad, middle + pad];
  } else {
    const model = deltaTModel(row);
    const first = new Instant(julianDate(input['after_ut_jd']), model).tdb.value;
    const eclipseRow = row.fn.endsWith('eclipse');
    const pad = (eclipseRow ? 1000 : 30) / 86400;
    const last = 'end_ut_jd' in input ? new Instant(julianDate(input['end_ut_jd']), model).tdb.value
      : first + (input['window_days'] ?? 370);
    span = [first - pad, last + pad];
  }
  return ephemeris.coverage.intervals.some(({ startSeconds, endSeconds }) =>
    2451545.0 + startSeconds / 86400 <= span[0] && span[1] <= 2451545.0 + endSeconds / 86400);
}
