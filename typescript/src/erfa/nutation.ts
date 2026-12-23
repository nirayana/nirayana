// SPDX-License-Identifier: BSD-3-Clause
// IAU 2000A nutation with IAU 2006 adjustments,
// translated from nut00a.c and nut06a.c of ERFA 2.0.1.
// Copyright (C) 2013-2023, NumFOCUS Foundation.
// Derived, with permission, from the SOFA library. This is a modified version
// of ERFA and is not endorsed by its authors; see the ERFA licence in NOTICE.

import { ARCSECONDS_TO_RADIANS, centuries, TURN_ARCSECONDS, TWO_PI } from './constants.js';
import {
  fae03, faf03, faju03, fal03, fama03, fame03, faom03, fapa03, fasa03, faur03, fave03,
} from './fundamentalArguments.js';
import { LUNI_SOLAR, PLANETARY } from './nutationTables.js';

/** Units of 0.1 microarcsecond to radians. */
const UNIT = ARCSECONDS_TO_RADIANS / 1e7;

/** Nutation in longitude and obliquity, in radians. */
export type Nutation = readonly [longitude: number, obliquity: number];

/** Nutation, IAU 2000A model (MHB2000 luni-solar and planetary terms). */
export function nut00a(date1: number, date2: number): Nutation {
  const t = centuries(date1, date2);

  // Luni-solar nutation. Two arguments keep the MHB2000 constants.
  const el = fal03(t);
  const elp = ((1287104.79305 + t * (129596581.0481 + t * (-0.5532 + t * (0.000136 + t * (-0.00001149)))))
    % TURN_ARCSECONDS) * ARCSECONDS_TO_RADIANS;
  const f = faf03(t);
  const d = ((1072260.70369 + t * (1602961601.2090 + t * (-6.3706 + t * (0.006593 + t * (-0.00003169)))))
    % TURN_ARCSECONDS) * ARCSECONDS_TO_RADIANS;
  const om = faom03(t);
  const ls = LUNI_SOLAR;
  let dp = 0.0;
  let de = 0.0;
  for (let i = ls.length - 11; i >= 0; i -= 11) {
    const argument = (ls[i]! * el + ls[i + 1]! * elp + ls[i + 2]! * f + ls[i + 3]! * d + ls[i + 4]! * om) % TWO_PI;
    const sine = Math.sin(argument);
    const cosine = Math.cos(argument);
    dp += (ls[i + 5]! + ls[i + 6]! * t) * sine + ls[i + 7]! * cosine;
    de += (ls[i + 8]! + ls[i + 9]! * t) * cosine + ls[i + 10]! * sine;
  }
  const luniSolarLongitude = dp * UNIT;
  const luniSolarObliquity = de * UNIT;

  // Planetary nutation, with the simplified MHB2000 lunar arguments.
  const al = (2.35555598 + 8328.6914269554 * t) % TWO_PI;
  const af = (1.627905234 + 8433.466158131 * t) % TWO_PI;
  const ad = (5.198466741 + 7771.3771468121 * t) % TWO_PI;
  const aom = (2.18243920 - 33.757045 * t) % TWO_PI;
  const apa = fapa03(t);
  const alme = fame03(t);
  const alve = fave03(t);
  const alea = fae03(t);
  const alma = fama03(t);
  const alju = faju03(t);
  const alsa = fasa03(t);
  const alur = faur03(t);
  const alne = (5.321159000 + 3.8127774000 * t) % TWO_PI;
  const pl = PLANETARY;
  dp = 0.0;
  de = 0.0;
  for (let i = pl.length - 17; i >= 0; i -= 17) {
    const argument = (pl[i]! * al + pl[i + 1]! * af + pl[i + 2]! * ad + pl[i + 3]! * aom
      + pl[i + 4]! * alme + pl[i + 5]! * alve + pl[i + 6]! * alea + pl[i + 7]! * alma
      + pl[i + 8]! * alju + pl[i + 9]! * alsa + pl[i + 10]! * alur + pl[i + 11]! * alne
      + pl[i + 12]! * apa) % TWO_PI;
    const sine = Math.sin(argument);
    const cosine = Math.cos(argument);
    dp += pl[i + 13]! * sine + pl[i + 14]! * cosine;
    de += pl[i + 15]! * sine + pl[i + 16]! * cosine;
  }
  return [luniSolarLongitude + dp * UNIT, luniSolarObliquity + de * UNIT];
}

/** IAU 2000A nutation adjusted to match IAU 2006 precession. */
export function nut06a(date1: number, date2: number): Nutation {
  const fj2 = -2.7774e-6 * centuries(date1, date2);
  const [dp, de] = nut00a(date1, date2);
  return [dp + dp * (0.4697e-6 + fj2), de + de * fj2];
}
