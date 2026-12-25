// SPDX-License-Identifier: MIT
import { JulianDate } from './calendar.js';
import { nut06a } from './erfa/nutation.js';
import { p06eGeneralPrecession } from './erfa/precession.js';
import { PositionError } from './errors.js';
import { DEGREES, wrapDegrees } from './math.js';
import { finiteNumber, requireBoolean, requireChoice, resolveOptions } from './options.js';
import { Instant } from './time.js';

export type AyanamsaName = 'tropical' | 'lahiri' | 'krishnamurti' | 'raman' | 'fagan_bradley' | 'yukteshwar';

/** `reference_j2000` selects a compatibility fit; see docs/AYANAMSA-ANCHORS.md. */
export type AyanamsaAnchorMode = 'explicit' | 'reference_j2000';

export interface AyanamsaOptions {
  /** TT epoch of the anchor. Required, with `epochDegrees`, in explicit mode. */
  readonly epoch?: JulianDate | number | undefined;
  /** Mean ayanamsa at the epoch, in degrees. */
  readonly epochDegrees?: number | undefined;
  /** Add the current nutation in longitude. Default false. */
  readonly includeNutation?: boolean | undefined;
  readonly anchorMode?: AyanamsaAnchorMode | undefined;
}

// Exact maintainer-supplied fits; see docs/AYANAMSA-ANCHORS.md.
const REFERENCE_J2000: Readonly<Record<Exclude<AyanamsaName, 'tropical'>, number>> = {
  lahiri: 23.8570923254552,
  krishnamurti: 23.760240012072813,
  raman: 22.41079101207282,
  fagan_bradley: 24.740299966181283,
  yukteshwar: 22.47880299955449,
};
const NAMES = ['tropical', ...Object.keys(REFERENCE_J2000)];

/** An explicit epoch anchor propagated by IAU 2006 general precession. */
export class Ayanamsa {
  readonly name: AyanamsaName;
  readonly epoch: JulianDate | undefined;
  readonly epochDegrees: number | undefined;
  readonly includeNutation: boolean;
  readonly anchorMode: AyanamsaAnchorMode;

  constructor(name: AyanamsaName, options: AyanamsaOptions = {}) {
    requireChoice(name, NAMES, 'ayanamsa', PositionError);
    let { epoch, epochDegrees, includeNutation, anchorMode } = resolveOptions<{
      epoch: JulianDate | number | undefined;
      epochDegrees: number | undefined;
      includeNutation: boolean;
      anchorMode: AyanamsaAnchorMode;
    }>({ epoch: undefined, epochDegrees: undefined, includeNutation: false, anchorMode: 'explicit' },
      options, PositionError);
    requireBoolean(includeNutation, 'includeNutation', PositionError);
    requireChoice(anchorMode, ['explicit', 'reference_j2000'], 'anchorMode', PositionError);
    if (anchorMode === 'reference_j2000') {
      if (name === 'tropical' || epoch !== undefined || epochDegrees !== undefined) {
        throw new PositionError('reference_j2000 requires a non-tropical name and no explicit anchor');
      }
      epoch = 2451545.0;
      epochDegrees = REFERENCE_J2000[name];
    }
    if (name === 'tropical') {
      if (epoch !== undefined || epochDegrees !== undefined || includeNutation) {
        throw new PositionError('tropical is exactly zero and accepts no anchor or nutation');
      }
    } else {
      if (epoch === undefined || epochDegrees === undefined) {
        throw new PositionError(
          `${name} requires explicit epoch (TT) and mean epochDegrees; historical anchor is open`);
      }
      finiteNumber(epochDegrees, 'epochDegrees', PositionError);
      if (!(epoch instanceof JulianDate)) epoch = JulianDate.fromValue(epoch);
    }
    this.name = name;
    this.epoch = epoch;
    this.epochDegrees = epochDegrees;
    this.includeNutation = includeNutation;
    this.anchorMode = anchorMode;
    Object.freeze(this);
  }

  get provenance(): string {
    if (this.anchorMode === 'reference_j2000') return 'fitted to a reference implementation at J2000, not published';
    return this.name === 'tropical' ? 'zero by definition' : 'caller-supplied explicit anchor';
  }

  /** Ayanamsa at the instant's TT, in degrees. Needs no kernel. */
  degrees(at: Instant): number {
    if (!(at instanceof Instant)) throw new PositionError('ayanamsa requires an Instant');
    if (this.epoch === undefined || this.epochDegrees === undefined) return 0.0;
    const [first, second] = at.tt.parts;
    const before = p06eGeneralPrecession(...this.epoch.parts);
    const after = p06eGeneralPrecession(first, second);
    let value = this.epochDegrees + (after - before) * DEGREES;
    if (this.includeNutation) value += nut06a(first, second)[0] * DEGREES;
    return wrapDegrees(value);
  }
}

/** `mean_equinox` excludes nutation from sidereal output; `apparent` keeps the caller's equinox. */
export type SiderealConvention = 'mean_equinox' | 'apparent';

/** A sidereal zodiac: an ayanamsa and the equinox it is subtracted from. */
export class Sidereal {
  readonly ayanamsa: Ayanamsa;
  readonly convention: SiderealConvention;

  constructor(ayanamsa: Ayanamsa, convention: SiderealConvention = 'mean_equinox') {
    if (!(ayanamsa instanceof Ayanamsa)) {
      throw new PositionError('Sidereal requires an explicit Ayanamsa definition');
    }
    requireChoice(convention, ['mean_equinox', 'apparent'], 'sidereal convention', PositionError);
    this.ayanamsa = ayanamsa;
    this.convention = convention;
    Object.freeze(this);
  }

  get usesMeanEquinox(): boolean {
    return this.ayanamsa.name !== 'tropical' && this.convention === 'mean_equinox';
  }

  degrees(at: Instant): number {
    return this.ayanamsa.degrees(at);
  }
}

/** Output zodiac. A bare `Ayanamsa` uses the `mean_equinox` convention. */
export type Zodiac = 'tropical' | Ayanamsa | Sidereal;

export const TROPICAL = new Sidereal(new Ayanamsa('tropical'));

export function zodiacDefinition(zodiac: Zodiac = 'tropical'): Sidereal {
  if (zodiac === 'tropical') return TROPICAL;
  if (zodiac instanceof Sidereal) return zodiac;
  if (zodiac instanceof Ayanamsa) return new Sidereal(zodiac);
  throw new PositionError('zodiac must be tropical or an explicit Sidereal definition');
}
