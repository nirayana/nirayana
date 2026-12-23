// SPDX-License-Identifier: BSD-3-Clause
// Aberration and light deflection,
// translated from ab.c, ld.c, pdp.c and pxp.c of ERFA 2.0.1.
// Copyright (C) 2013-2023, NumFOCUS Foundation.
// Derived, with permission, from the SOFA library. This is a modified version
// of ERFA and is not endorsed by its authors; see the ERFA licence in NOTICE.

import type { Vector3 } from '../math.js';
import { SUN_SCHWARZSCHILD_AU } from './constants.js';

function pdp(a: Vector3, b: Vector3): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

function pxp(a: Vector3, b: Vector3): Vector3 {
  return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
}

/**
 * Apply aberration to transform a natural direction into a proper direction.
 *
 * @param pnat natural direction to the source (unit vector)
 * @param v observer barycentric velocity in units of c
 * @param s distance between the Sun and the observer in au
 * @param bm1 sqrt(1-|v|^2), the reciprocal of the Lorentz factor
 */
export function ab(pnat: Vector3, v: Vector3, s: number, bm1: number): Vector3 {
  const pdv = pdp(pnat, v);
  const w1 = 1.0 + pdv / (1.0 + bm1);
  const w2 = SUN_SCHWARZSCHILD_AU / s;
  const component = (i: 0 | 1 | 2): number => pnat[i] * bm1 + w1 * v[i] + w2 * (v[i] - pdv * pnat[i]);
  const p: Vector3 = [component(0), component(1), component(2)];
  const r = Math.sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]);
  return [p[0] / r, p[1] / r, p[2] / r];
}

/**
 * Apply light deflection by a solar-system body.
 *
 * @param bm mass of the gravitating body in solar masses
 * @param p direction from observer to source (unit vector)
 * @param q direction from body to source (unit vector)
 * @param e direction from body to observer (unit vector)
 * @param em distance from body to observer in au
 * @param dlim deflection limiter
 */
export function ld(bm: number, p: Vector3, q: Vector3, e: Vector3, em: number, dlim: number): Vector3 {
  const qdqpe = pdp(q, [q[0] + e[0], q[1] + e[1], q[2] + e[2]]);
  const w = bm * SUN_SCHWARZSCHILD_AU / em / Math.max(qdqpe, dlim);
  const peq = pxp(p, pxp(e, q));
  return [p[0] + w * peq[0], p[1] + w * peq[1], p[2] + w * peq[2]];
}
