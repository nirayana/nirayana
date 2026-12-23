// SPDX-License-Identifier: MIT

export type Vector3 = readonly [number, number, number];
export type Matrix3 = readonly [Vector3, Vector3, Vector3];

export const DEGREES = 180.0 / Math.PI;
export const RADIANS = Math.PI / 180.0;
export const HOURS = 12.0 / Math.PI;

/** Remainder carrying the sign of a positive divisor. */
export function modulo(value: number, divisor: number): number {
  const remainder = value % divisor;
  // Adding zero turns a negative zero into zero.
  return remainder < 0 ? remainder + divisor : remainder + 0.0;
}

export function wrapDegrees(value: number): number {
  return modulo(value, 360.0);
}

export function dot(a: Vector3, b: Vector3): number {
  return (a[0] * b[0] + a[1] * b[1]) + a[2] * b[2];
}

export function norm(a: Vector3): number {
  return Math.sqrt(dot(a, a));
}

export function add(a: Vector3, b: Vector3): Vector3 {
  return [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
}

export function subtract(a: Vector3, b: Vector3): Vector3 {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

export function multiply(matrix: Matrix3, vector: Vector3): Vector3 {
  return [dot(matrix[0], vector), dot(matrix[1], vector), dot(matrix[2], vector)];
}

export function transpose(m: Matrix3): Matrix3 {
  return [
    [m[0][0], m[1][0], m[2][0]],
    [m[0][1], m[1][1], m[2][1]],
    [m[0][2], m[1][2], m[2][2]],
  ];
}
