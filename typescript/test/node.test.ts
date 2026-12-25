// SPDX-License-Identifier: MIT
// The Node entry point: both loaders, both path forms, and typed errors for files that cannot be used.
import assert from 'node:assert/strict';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { Ephemeris, InvalidSPKError, Instant, SPKError } from 'nirayana';
import { openEphemeris, openEphemerisSync } from 'nirayana/node';
import { ROOT, subset } from './fixtures.ts';

const loaders: [string, (path: string | URL) => Promise<Ephemeris>][] = [
  ['openEphemeris', openEphemeris],
  ['openEphemerisSync', async (path) => openEphemerisSync(path)],
];
const both = (path: string): (string | URL)[] => [path, pathToFileURL(path)];

for (const [name, open] of loaders) {
  test(`${name} opens a kernel by path and by URL`, async () => {
    const at = new Instant(2460409.25);
    for (const path of both(join(ROOT, 'tests/data/de440-test.bsp'))) {
      const ephemeris = await open(path);
      assert.ok(ephemeris instanceof Ephemeris);
      assert.deepEqual(ephemeris.position('mars', at), subset.position('mars', at));
    }
  });

  test(`${name} reports an unreadable file as SPKError with its cause`, async () => {
    for (const [path, code] of [[join(ROOT, 'no such file.bsp'), 'ENOENT'], [ROOT, 'EISDIR']] as const) {
      for (const form of both(path)) {
        await assert.rejects(open(form), (error: Error) => {
          assert.ok(error instanceof SPKError && !(error instanceof InvalidSPKError));
          assert.match(error.message, /^cannot read SPK file: /);
          assert.equal((error.cause as NodeJS.ErrnoException).code, code);
          return true;
        });
      }
    }
  });

  test(`${name} reports a file that is not SPK as InvalidSPKError`, async () => {
    for (const path of both(fileURLToPath(import.meta.url))) await assert.rejects(open(path), InvalidSPKError);
  });
}
