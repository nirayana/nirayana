// SPDX-License-Identifier: MIT
// Node file loading, kept apart so that browser code never imports node: modules.
import { readFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { Ephemeris, SPKError } from './index.js';

function unreadable(cause: unknown): SPKError {
  const error = new SPKError(`cannot read SPK file: ${cause instanceof Error ? cause.message : String(cause)}`);
  error.cause = cause;
  return error;
}

/** Read an SPK kernel from disk and open it. */
export async function openEphemeris(path: string | URL): Promise<Ephemeris> {
  let data: Uint8Array;
  try {
    data = await readFile(path);
  } catch (error) {
    throw unreadable(error);
  }
  return new Ephemeris(data);
}

/** Read an SPK kernel from disk and open it, blocking until done. */
export function openEphemerisSync(path: string | URL): Ephemeris {
  let data: Uint8Array;
  try {
    data = readFileSync(path);
  } catch (error) {
    throw unreadable(error);
  }
  return new Ephemeris(data);
}
