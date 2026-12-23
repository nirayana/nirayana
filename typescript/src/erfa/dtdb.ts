// SPDX-License-Identifier: BSD-3-Clause
// TDB minus TT,
// translated from dtdb.c of ERFA 2.0.1.
// Copyright (C) 2013-2023, NumFOCUS Foundation.
// Derived, with permission, from the SOFA library. This is a modified version
// of ERFA and is not endorsed by its authors; see the ERFA licence in NOTICE.

import { DAYS_PER_MILLENNIUM, DEGREES_TO_RADIANS, J2000, TWO_PI } from './constants.js';
import { FAIRHEAD } from './dtdbTable.js';

function series(t: number, first: number, last: number): number {
  let sum = 0;
  for (let j = last; j >= first; j--) {
    const at = 3 * j;
    sum += FAIRHEAD[at]! * Math.sin(FAIRHEAD[at + 1]! * t + FAIRHEAD[at + 2]!);
  }
  return sum;
}

/**
 * TDB minus TT in seconds.
 *
 * @param date1 first part of the TDB (or TT) Julian date
 * @param date2 second part
 * @param ut UT1 as a fraction of one day
 * @param elong east longitude in radians
 * @param u distance from Earth's spin axis in km
 * @param v distance north of the equatorial plane in km
 */
export function dtdb(date1: number, date2: number, ut: number, elong: number, u: number, v: number): number {
  const t = ((date1 - J2000) + date2) / DAYS_PER_MILLENNIUM;
  const tsol = (ut % 1.0) * TWO_PI + elong;
  const w = t / 3600.0;
  const elsun = ((280.46645683 + 1296027711.03429 * w) % 360.0) * DEGREES_TO_RADIANS;
  const emsun = ((357.52910918 + 1295965810.481 * w) % 360.0) * DEGREES_TO_RADIANS;
  const d = ((297.85019547 + 16029616012.090 * w) % 360.0) * DEGREES_TO_RADIANS;
  const elj = ((34.35151874 + 109306899.89453 * w) % 360.0) * DEGREES_TO_RADIANS;
  const els = ((50.07744430 + 44046398.47038 * w) % 360.0) * DEGREES_TO_RADIANS;
  const wt = 0.00029e-10 * u * Math.sin(tsol + elsun - els)
    + 0.00100e-10 * u * Math.sin(tsol - 2.0 * emsun)
    + 0.00133e-10 * u * Math.sin(tsol - d)
    + 0.00133e-10 * u * Math.sin(tsol + elsun - elj)
    - 0.00229e-10 * u * Math.sin(tsol + 2.0 * elsun + emsun)
    - 0.02200e-10 * v * Math.cos(elsun + emsun)
    + 0.05312e-10 * u * Math.sin(tsol - emsun)
    - 0.13677e-10 * u * Math.sin(tsol + 2.0 * elsun)
    - 1.31840e-10 * v * Math.cos(elsun)
    + 3.17679e-10 * u * Math.sin(tsol);
  const w0 = series(t, 0, 473);
  const w1 = series(t, 474, 678);
  const w2 = series(t, 679, 763);
  const w3 = series(t, 764, 783);
  const w4 = series(t, 784, 786);
  const wf = t * (t * (t * (t * w4 + w3) + w2) + w1) + w0;
  // Adjustments to use JPL planetary masses instead of IAU.
  const wj = 0.00065e-6 * Math.sin(6069.776754 * t + 4.021194)
    + 0.00033e-6 * Math.sin(213.299095 * t + 5.543132)
    + (-0.00196e-6 * Math.sin(6208.294251 * t + 5.696701))
    + (-0.00173e-6 * Math.sin(74.781599 * t + 2.435900))
    + 0.03638e-6 * t * t;
  return wt + wf + wj;
}
