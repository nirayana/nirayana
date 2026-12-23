// SPDX-License-Identifier: BSD-3-Clause
// Rotation matrix from Fukushima-Williams angles,
// translated from fw2m.c, ir.c, rx.c and rz.c of ERFA 2.0.1.
// Copyright (C) 2013-2023, NumFOCUS Foundation.
// Derived, with permission, from the SOFA library. This is a modified version
// of ERFA and is not endorsed by its authors; see the ERFA licence in NOTICE.

import type { Matrix3, Vector3 } from '../math.js';

const IDENTITY: Matrix3 = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]];

/** c*a + s*b, by component. */
function combine(c: number, a: Vector3, s: number, b: Vector3): Vector3 {
  return [c * a[0] + s * b[0], c * a[1] + s * b[1], c * a[2] + s * b[2]];
}

/** Rotate a matrix about the x-axis. */
export function rx(phi: number, r: Matrix3): Matrix3 {
  const s = Math.sin(phi);
  const c = Math.cos(phi);
  return [r[0], combine(c, r[1], s, r[2]), combine(-s, r[1], c, r[2])];
}

/** Rotate a matrix about the z-axis. */
export function rz(psi: number, r: Matrix3): Matrix3 {
  const s = Math.sin(psi);
  const c = Math.cos(psi);
  return [combine(c, r[0], s, r[1]), combine(-s, r[0], c, r[1]), r[2]];
}

/** Form a rotation matrix from the Fukushima-Williams angles. */
export function fw2m(gamma: number, phi: number, psi: number, epsilon: number): Matrix3 {
  return rx(-epsilon, rz(-psi, rx(phi, rz(gamma, IDENTITY))));
}
