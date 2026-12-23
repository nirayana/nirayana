// SPDX-License-Identifier: BSD-3-Clause
// IERS 2003 fundamental arguments,
// translated from fal03.c, falp03.c, faf03.c, fad03.c, faom03.c, fame03.c, fave03.c, fae03.c, fama03.c, faju03.c, fasa03.c, faur03.c and fapa03.c of ERFA 2.0.1.
// Copyright (C) 2013-2023, NumFOCUS Foundation.
// Derived, with permission, from the SOFA library. This is a modified version
// of ERFA and is not endorsed by its authors; see the ERFA licence in NOTICE.

import { ARCSECONDS_TO_RADIANS, TURN_ARCSECONDS, TWO_PI } from './constants.js';

// Every argument takes TDB Julian centuries since J2000.0 and returns radians.

/** Mean anomaly of the Moon. */
export function fal03(t: number): number {
  return ((485868.249036 + t * (1717915923.2178 + t * (31.8792 + t * (0.051635 + t * (-0.00024470)))))
    % TURN_ARCSECONDS) * ARCSECONDS_TO_RADIANS;
}

/** Mean anomaly of the Sun. */
export function falp03(t: number): number {
  return ((1287104.793048 + t * (129596581.0481 + t * (-0.5532 + t * (0.000136 + t * (-0.00001149)))))
    % TURN_ARCSECONDS) * ARCSECONDS_TO_RADIANS;
}

/** Mean longitude of the Moon minus that of its ascending node. */
export function faf03(t: number): number {
  return ((335779.526232 + t * (1739527262.8478 + t * (-12.7512 + t * (-0.001037 + t * (0.00000417)))))
    % TURN_ARCSECONDS) * ARCSECONDS_TO_RADIANS;
}

/** Mean elongation of the Moon from the Sun. */
export function fad03(t: number): number {
  return ((1072260.703692 + t * (1602961601.2090 + t * (-6.3706 + t * (0.006593 + t * (-0.00003169)))))
    % TURN_ARCSECONDS) * ARCSECONDS_TO_RADIANS;
}

/** Mean longitude of the Moon's ascending node. */
export function faom03(t: number): number {
  return ((450160.398036 + t * (-6962890.5431 + t * (7.4722 + t * (0.007702 + t * (-0.00005939)))))
    % TURN_ARCSECONDS) * ARCSECONDS_TO_RADIANS;
}

/** Mean longitude of Mercury. */
export function fame03(t: number): number {
  return (4.402608842 + 2608.7903141574 * t) % TWO_PI;
}

/** Mean longitude of Venus. */
export function fave03(t: number): number {
  return (3.176146697 + 1021.3285546211 * t) % TWO_PI;
}

/** Mean longitude of Earth. */
export function fae03(t: number): number {
  return (1.753470314 + 628.3075849991 * t) % TWO_PI;
}

/** Mean longitude of Mars. */
export function fama03(t: number): number {
  return (6.203480913 + 334.0612426700 * t) % TWO_PI;
}

/** Mean longitude of Jupiter. */
export function faju03(t: number): number {
  return (0.599546497 + 52.9690962641 * t) % TWO_PI;
}

/** Mean longitude of Saturn. */
export function fasa03(t: number): number {
  return (0.874016757 + 21.3299104960 * t) % TWO_PI;
}

/** Mean longitude of Uranus. */
export function faur03(t: number): number {
  return (5.481293872 + 7.4781598567 * t) % TWO_PI;
}

/** General accumulated precession in longitude. */
export function fapa03(t: number): number {
  return (0.024381750 + 0.00000538691 * t) * t;
}
