// SPDX-License-Identifier: MIT
// Evaluate the workload of bench/typescript_parity.py: JSON cases on stdin, JSON values on stdout.
import { readFileSync } from 'node:fs';
import {
  Ayanamsa, CalendarDate, ConstantDeltaT, DefaultDeltaT, defaultEclipseOptions, defaultEventOptions, defaultPositionOptions,
  Instant, JulianDate, Observer, Sidereal, type EventResult, type Zodiac,
} from 'nirayana';
import { openEphemerisSync } from 'nirayana/node';
import { ab, ld } from '../dist/erfa/astrometry.js';
import { dtdb } from '../dist/erfa/dtdb.js';
import * as f from '../dist/erfa/fundamentalArguments.js';
import { nut00a, nut06a } from '../dist/erfa/nutation.js';
import { p06eGeneralPrecession, pfw06 } from '../dist/erfa/precession.js';
import { fw2m } from '../dist/erfa/rotation.js';
import { era00, gmst06, gst06, s06 } from '../dist/erfa/siderealTime.js';

type Case = { fn: string; day: number; hour: number; dt: number | null } & Record<string, any>;

const eph = openEphemerisSync(process.argv[2]!);

function zodiac(raw: { name: string; convention: 'mean_equinox' | 'apparent' } | null): Zodiac {
  if (raw === null) return 'tropical';
  return new Sidereal(new Ayanamsa(raw.name as 'lahiri', { anchorMode: 'reference_j2000' }), raw.convention);
}

function event(result: EventResult): unknown[] {
  if (result.status === 'event') return ['event', null, result.time.ut.dayNumber, result.time.ut.hour];
  return [result.status, result.status === 'no_event' ? result.reason : null];
}

const camelCase = (options: object = {}): object => Object.fromEntries(Object.entries(options)
  .map(([key, value]) => [key.replace(/_(.)/g, (_, letter: string) => letter.toUpperCase()), value]));
const snakeCase = (options: object): object => Object.fromEntries(Object.entries(options)
  .map(([key, value]) => [key.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`), value]));

/** Every translated routine, in the order of the script's ERFA table. */
function erfa(item: Case): number[] {
  const [first, second] = [item.day - 0.5, item.hour / 24];
  const ut = second - 0.0007;
  const t = ((first - 2451545) + second) / 36525;
  const { gamma, phi, psi, epsilon } = pfw06(first, second);
  const nutation = nut06a(first, second);
  const matrix = fw2m(gamma, phi, psi + nutation[0], epsilon + nutation[1]);
  const { p, q, v, sun, site: [elong, u, axial] } = item as any;
  const slowing = Math.sqrt(1 - (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]));
  return [
    ...[f.fal03, f.falp03, f.faf03, f.fad03, f.faom03, f.fame03, f.fave03, f.fae03, f.fama03, f.faju03, f.fasa03,
      f.faur03, f.fapa03].map((routine) => routine(t)),
    ...nut00a(first, second), ...nutation, gamma, phi, psi, epsilon, p06eGeneralPrecession(first, second),
    ...matrix.flat(), era00(first, ut), gmst06(first, ut, first, second),
    s06(first, second, matrix[2][0], matrix[2][1]), gst06(first, ut, first, second, matrix),
    dtdb(first, second, item.hour / 24, elong, u, axial), ...ab(p, v, sun, slowing), ...ld(1.0, p, q, p, sun, 1e-6),
  ];
}

function evaluate(item: Case): unknown[] {
  if (item.fn === 'erfa') return erfa(item);
  const model = item.dt === null ? undefined : new ConstantDeltaT(item.dt);
  const at = new Instant(new JulianDate(item.day, item.hour), model);
  const observer = () => new Observer(item['latitude'], item['longitude'], item['elevation']);
  const options = camelCase(item['options']);
  switch (item.fn) {
    case 'defaults':
      return [defaultPositionOptions, defaultEventOptions, defaultEclipseOptions].map(snakeCase);
    case 'model': {
      const custom = new DefaultDeltaT({
        extrapolationJoin: item['join'] ?? undefined, observationStart: new JulianDate(item['start']),
      });
      const inverse = Instant.fromTt(at.ut, custom).ut;
      return [custom.seconds(at.ut), custom.regime(at.ut), custom.extrapolationJoin, inverse.dayNumber, inverse.hour];
    }
    case 'time':
      return [at.deltaTSeconds, at.tt.dayNumber, at.tt.hour, at.tdb.dayNumber, at.tdb.hour, at.tdbMinusTtSeconds];
    case 'calendar': {
      const date = at.ut.toCalendar(item['calendar']);
      const back = new CalendarDate(date.year, date.month, date.day, date.hour, date.calendar).toJulianDate();
      return [date.year, date.month, date.day, date.hour, date.dayOfWeek, back.dayNumber, back.hour];
    }
    case 'spk': {
      const { position, velocity } = eph.state(item['target'], item['center'], at);
      return [...position, ...velocity];
    }
    case 'position': {
      const p = eph.position(item['body'], at, {
        zodiac: zodiac(item['zodiac']), frame: item['frame'], origin: item['origin'], equinox: item['equinox'],
      });
      return [p.longitude, p.latitude, p.distance, p.longitudeSpeed, p.latitudeSpeed, p.distanceSpeed];
    }
    case 'ayanamsa':
      return [new Ayanamsa(item['name'], { anchorMode: 'reference_j2000', includeNutation: item['nutation'] }).degrees(at)];
    case 'orientation': {
      const o = at.earthOrientation();
      return [o.meanObliquity, o.trueObliquity, o.nutationLongitude, o.nutationObliquity,
        at.siderealTime({ longitude: item['longitude'] }), at.siderealTime({ kind: 'mean' })];
    }
    case 'angles': {
      const a = at.angles({ latitude: item['latitude'], longitude: item['longitude'], zodiac: zodiac(item['zodiac']) });
      return [a.ascendant, a.mc, a.armc, ...a.wholeSignCusps];
    }
    case 'altitude': {
      const a = eph.eventAltitude(item['body'], at, observer(), options);
      return [a.center, a.semidiameter, a.clearance];
    }
    case 'series':
      return eph.riseSetSeries(item['body'], at, item['days'], observer())
        .flatMap(({ rise, set }) => [event(rise), event(set)]);
    case 'eclipses':
      return eph.eclipses(at, new Instant(new JulianDate(item.day + item['days'], item.hour), model), options)
        .map(({ body, kind, time }) => [body, kind, time.tt.dayNumber, time.tt.hour]);
    default:
      throw new Error(`unknown case ${item.fn}`);
  }
}

const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
process.stdout.write(JSON.stringify(cases.map(evaluate)));
