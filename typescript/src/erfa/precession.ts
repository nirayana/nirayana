// SPDX-License-Identifier: BSD-3-Clause
// IAU 2006 obliquity and precession angles,
// translated from obl06.c, pfw06.c and p06e.c (general precession only) of ERFA 2.0.1.
// Copyright (C) 2013-2023, NumFOCUS Foundation.
// Derived, with permission, from the SOFA library. This is a modified version
// of ERFA and is not endorsed by its authors; see the ERFA licence in NOTICE.

import { ARCSECONDS_TO_RADIANS, centuries } from './constants.js';

/** Mean obliquity of the ecliptic, IAU 2006, in radians. */
export function obl06(date1: number, date2: number): number {
  const t = centuries(date1, date2);
  return (84381.406 + (-46.836769 + (-0.0001831 + (0.00200340 + (-0.000000576
    + (-0.0000000434) * t) * t) * t) * t) * t) * ARCSECONDS_TO_RADIANS;
}

export interface FukushimaWilliamsAngles {
  readonly gamma: number;
  readonly phi: number;
  readonly psi: number;
  readonly epsilon: number;
}

/** Fukushima-Williams bias-precession angles, IAU 2006, in radians. */
export function pfw06(date1: number, date2: number): FukushimaWilliamsAngles {
  const t = centuries(date1, date2);
  const gamma = (-0.052928 + (10.556378 + (0.4932044 + (-0.00031238 + (-0.000002788
    + (0.0000000260) * t) * t) * t) * t) * t) * ARCSECONDS_TO_RADIANS;
  const phi = (84381.412819 + (-46.811016 + (0.0511268 + (0.00053289 + (-0.000000440
    + (-0.0000000176) * t) * t) * t) * t) * t) * ARCSECONDS_TO_RADIANS;
  const psi = (-0.041775 + (5038.481484 + (1.5584175 + (-0.00018522 + (-0.000026452
    + (-0.0000000148) * t) * t) * t) * t) * t) * ARCSECONDS_TO_RADIANS;
  return { gamma, phi, psi, epsilon: obl06(date1, date2) };
}

/** General precession in longitude p_A, IAU 2006, in radians. */
export function p06eGeneralPrecession(date1: number, date2: number): number {
  const t = centuries(date1, date2);
  return (5028.796195 + (1.1054348 + (0.00007964 + (-0.000023857
    + (-0.0000000383) * t) * t) * t) * t) * t * ARCSECONDS_TO_RADIANS;
}
