// SPDX-License-Identifier: MIT
// The core entry point must load without Node: no import leaves dist, no Node or DOM global is used.
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createContext, SourceTextModule } from 'node:vm';
import * as library from 'nirayana';
import { ROOT } from './fixtures.ts';

const core = new URL('../dist/index.js', import.meta.url);

function graph(entry: URL, seen = new Map<string, string>()): Map<string, string> {
  if (seen.has(entry.href)) return seen;
  const source = readFileSync(entry, 'utf8');
  seen.set(entry.href, source);
  for (const [, specifier] of source.matchAll(/\b(?:from|import)\s*\(?\s*['"]([^'"]+)['"]/g)) {
    assert.match(specifier!, /^\.\.?\//, `${entry.pathname} imports ${specifier}`);
    graph(new URL(specifier!, entry), seen);
  }
  return seen;
}

test('the core import graph is relative and never reaches the Node entry point', () => {
  const files = [...graph(core).keys()];
  assert.ok(files.length > 15);
  assert.ok(!files.some((file) => file.endsWith('/node.js')));
});

test('the core runs in a realm with ECMAScript globals only',
  { skip: SourceTextModule === undefined && 'NOT RUN: needs node --experimental-vm-modules' }, async () => {
    const context = createContext({});
    const modules = new Map<string, SourceTextModule>();
    const load = (url: URL): SourceTextModule => {
      let module = modules.get(url.href);
      if (module === undefined) {
        module = new SourceTextModule(readFileSync(url, 'utf8'), { context, identifier: url.href });
        modules.set(url.href, module);
      }
      return module;
    };
    const entry = load(core);
    await entry.link((specifier, parent) => load(new URL(specifier, parent.identifier)));
    await entry.evaluate();
    /** Every kind of calculation, with nothing but the module's own exports. */
    const results = ({ Ayanamsa, Ephemeris, Instant, Observer }: typeof import('nirayana')): string => {
      const ephemeris = new Ephemeris(new Uint8Array(readFileSync(`${ROOT}tests/data/de440-test.bsp`)));
      const at = Instant.fromCalendar(2026, 3, 21, 12);
      const observer = new Observer(28.6, 77.2, 200);
      const zodiac = new Ayanamsa('lahiri', { anchorMode: 'reference_j2000' });
      return JSON.stringify([
        ephemeris.position('sun', at), ephemeris.position('moon', at, { zodiac }),
        at.angles({ latitude: 28.6, longitude: 77.2, zodiac }), at.siderealTime(), at.earthOrientation(),
        ephemeris.nextRise('sun', at, observer), ephemeris.riseSetSeries('moon', at, 2, observer),
        ephemeris.nextSolarEclipse(at), ephemeris.eclipses(at, Instant.fromCalendar(2027, 3, 21)),
        ephemeris.coverage.description,
      ]);
    };
    assert.equal(results(entry.namespace as typeof import('nirayana')), results(library));
  });

test('the package has no runtime dependencies', () => {
  const manifest = JSON.parse(readFileSync(fileURLToPath(new URL('../package.json', import.meta.url)), 'utf8'));
  assert.deepEqual(Object.keys(manifest.dependencies ?? {}), []);
  assert.deepEqual(Object.keys(manifest.exports), ['.', './node']);
});

test('module resolution that ignores exports finds the same files', () => {
  const root = new URL('../', import.meta.url);
  const manifest = JSON.parse(readFileSync(new URL('package.json', root), 'utf8'));
  const { '.': main, './node': node } = manifest.exports;
  assert.deepEqual([manifest.main, manifest.types], [main.default, main.types]);
  assert.deepEqual(manifest.typesVersions, { '*': { node: [node.types] } });
  for (const file of [main.default, main.types, node.default, node.types]) assert.ok(existsSync(new URL(file, root)), file);
});
