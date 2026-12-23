// SPDX-License-Identifier: BSD-3-Clause
// Earth rotation and sidereal time,
// translated from anp.c, era00.c, gmst06.c, gst06.c, bpn2xy.c, eors.c and s06.c of ERFA 2.0.1.
// Copyright (C) 2013-2023, NumFOCUS Foundation.
// Derived, with permission, from the SOFA library. This is a modified version
// of ERFA and is not endorsed by its authors; see the ERFA licence in NOTICE.

import type { Matrix3 } from '../math.js';
import { POLYNOMIAL, TERMS_0, TERMS_1, TERMS_2, TERMS_3, TERMS_4 } from './cioLocatorTables.js';
import { ARCSECONDS_TO_RADIANS, centuries, J2000, TWO_PI } from './constants.js';
import { fad03, fae03, faf03, fal03, falp03, faom03, fapa03, fave03 } from './fundamentalArguments.js';

/** Normalize an angle into the range 0 <= a < 2pi. */
export function anp(a: number): number {
  const w = a % TWO_PI;
  return w < 0 ? w + TWO_PI : w;
}

/** Earth rotation angle, IAU 2000, from a two-part UT1 date. */
export function era00(dj1: number, dj2: number): number {
  const d1 = dj1 < dj2 ? dj1 : dj2;
  const d2 = dj1 < dj2 ? dj2 : dj1;
  const t = d1 + (d2 - J2000);
  const f = (d1 % 1.0) + (d2 % 1.0);
  return anp(TWO_PI * (f + 0.7790572732640 + 0.00273781191135448 * t));
}

/** Greenwich mean sidereal time, IAU 2006, in radians. */
export function gmst06(uta: number, utb: number, tta: number, ttb: number): number {
  const t = centuries(tta, ttb);
  return anp(era00(uta, utb) + (0.014506 + (4612.156534 + (1.3915817 + (-0.00000044
    + (-0.000029956 + (-0.0000000368) * t) * t) * t) * t) * t) * ARCSECONDS_TO_RADIANS);
}

/** CIO locator s, given the CIP coordinates x and y; IAU 2006/2000A. */
export function s06(date1: number, date2: number, x: number, y: number): number {
  const t = centuries(date1, date2);
  const fa = [fal03(t), falp03(t), faf03(t), fad03(t), faom03(t), fave03(t), fae03(t), fapa03(t)];
  const evaluate = (start: number, terms: Float64Array): number => {
    let sum = start;
    for (let i = terms.length - 10; i >= 0; i -= 10) {
      let a = 0.0;
      for (let j = 0; j < 8; j++) a += terms[i + j]! * fa[j]!;
      sum += terms[i + 8]! * Math.sin(a) + terms[i + 9]! * Math.cos(a);
    }
    return sum;
  };
  const w0 = evaluate(POLYNOMIAL[0]!, TERMS_0);
  const w1 = evaluate(POLYNOMIAL[1]!, TERMS_1);
  const w2 = evaluate(POLYNOMIAL[2]!, TERMS_2);
  const w3 = evaluate(POLYNOMIAL[3]!, TERMS_3);
  const w4 = evaluate(POLYNOMIAL[4]!, TERMS_4);
  const w5 = POLYNOMIAL[5]!;
  return (w0 + (w1 + (w2 + (w3 + (w4 + w5 * t) * t) * t) * t) * t) * ARCSECONDS_TO_RADIANS - x * y / 2.0;
}

/** Equation of the origins, given the bias-precession-nutation matrix and s. */
export function eors(rnpb: Matrix3, s: number): number {
  const x = rnpb[2][0];
  const ax = x / (1.0 + rnpb[2][2]);
  const xs = 1.0 - ax * x;
  const ys = -ax * rnpb[2][1];
  const zs = -x;
  const p = rnpb[0][0] * xs + rnpb[0][1] * ys + rnpb[0][2] * zs;
  const q = rnpb[1][0] * xs + rnpb[1][1] * ys + rnpb[1][2] * zs;
  return p !== 0.0 || q !== 0.0 ? s - Math.atan2(q, p) : s;
}

/** Greenwich apparent sidereal time, IAU 2006, given the matrix, in radians. */
export function gst06(uta: number, utb: number, tta: number, ttb: number, rnpb: Matrix3): number {
  // The CIP coordinates are the matrix's bottom row (bpn2xy).
  const s = s06(tta, ttb, rnpb[2][0], rnpb[2][1]);
  return anp(era00(uta, utb) - eors(rnpb, s));
}
