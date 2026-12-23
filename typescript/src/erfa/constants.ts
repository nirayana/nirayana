// SPDX-License-Identifier: BSD-3-Clause
// Mathematical and astronomical constants,
// translated from erfam.h of ERFA 2.0.1.
// Copyright (C) 2013-2023, NumFOCUS Foundation.
// Derived, with permission, from the SOFA library. This is a modified version
// of ERFA and is not endorsed by its authors; see the ERFA licence in NOTICE.

export const TWO_PI = 6.283185307179586476925287;
export const DEGREES_TO_RADIANS = 1.745329251994329576923691e-2;
export const ARCSECONDS_TO_RADIANS = 4.848136811095359935899141e-6;
/** Arcseconds in a full circle. */
export const TURN_ARCSECONDS = 1296000.0;
/** Reference epoch J2000.0 as a Julian date. */
export const J2000 = 2451545.0;
export const DAYS_PER_CENTURY = 36525.0;
export const DAYS_PER_MILLENNIUM = 365250.0;
/** Schwarzschild radius of the Sun in au. */
export const SUN_SCHWARZSCHILD_AU = 1.97412574336e-8;

/** Julian centuries since J2000.0 of a two-part date. */
export function centuries(date1: number, date2: number): number {
  return ((date1 - J2000) + date2) / DAYS_PER_CENTURY;
}
