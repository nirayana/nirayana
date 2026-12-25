// SPDX-License-Identifier: MIT
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { isAbsolute, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { ConstantDeltaT, Ephemeris, Instant } from 'nirayana';

export const ROOT = fileURLToPath(new URL('../../', import.meta.url));
export const VECTORS = join(ROOT, 'tests/vectors');

/** The pin recorded in tools/fetch_de440.py. */
const DE440 = { bytes: 119799808, sha256: 'a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5' };

export const subset = new Ephemeris(readFileSync(join(ROOT, 'tests/data/de440-test.bsp')));

/**
 * Open verified full DE440 from NIRAYANA_DE440 or the cache described in
 * docs/KERNELS.md. Returns undefined, never a download, when there is none.
 * An empty NIRAYANA_DE440 forces the committed subset.
 */
export function fullKernel(): Ephemeris | undefined {
  const explicit = process.env['NIRAYANA_DE440'];
  if (explicit === '') return undefined;
  const location = process.env['XDG_CACHE_HOME'] ?? '';
  const cache = join(isAbsolute(location) ? location : join(homedir(), '.cache'), 'nirayana');
  const candidates = [join(cache, 'de440.bsp'), join(cache, 'release', DE440.sha256, 'de440.bsp')];
  const path = explicit ?? candidates.find(existsSync);
  if (path === undefined) return undefined;
  const data = readFileSync(path);
  if (data.length !== DE440.bytes || createHash('sha256').update(data).digest('hex') !== DE440.sha256) {
    throw new Error(`${path} does not match the pinned DE440 size and SHA-256`);
  }
  return new Ephemeris(data);
}

/** Signed difference reduced to half a turn either side of zero. */
export function separation(a: number, b: number, turn = 360): number {
  const wrapped = (a - b + turn / 2) % turn;
  return (wrapped < 0 ? wrapped + turn : wrapped) - turn / 2;
}

export function elapsedSeconds(a: Instant, b: Instant): number {
  return (a.ut.dayNumber - b.ut.dayNumber) * 86400 + (a.ut.hour - b.ut.hour) * 3600;
}

export function shift(instant: Instant, seconds: number): Instant {
  return new Instant(instant.ut.addingSeconds(seconds), new ConstantDeltaT(instant.deltaTSeconds));
}
