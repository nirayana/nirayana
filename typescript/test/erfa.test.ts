// SPDX-License-Identifier: MIT
// Prove the translated tables still equal the vendored C sources, number by number.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import * as locator from '../dist/erfa/cioLocatorTables.js';
import { FAIRHEAD } from '../dist/erfa/dtdbTable.js';
import { LUNI_SOLAR, PLANETARY } from '../dist/erfa/nutationTables.js';

function tableFromC(file: string, declaration: string): number[] {
  const source = readFileSync(new URL(`../../Sources/CERFA/${file}`, import.meta.url), 'utf8')
    .replace(/\/\*[\s\S]*?\*\//g, '');
  const at = source.indexOf(declaration);
  assert.notEqual(at, -1, `${file} has no ${declaration}`);
  const body = source.slice(source.indexOf('=', at) + 1, source.indexOf(';', at));
  return (body.replace(/([-+])\s+(?=[\d.])/g, '$1').match(/[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi) ?? []).map(Number);
}

test('series tables equal the vendored C sources', () => {
  const tables: [string, string, Float64Array, number][] = [
    ['nut00a.c', 'xls[]', LUNI_SOLAR, 678 * 11],
    ['nut00a.c', 'xpl[]', PLANETARY, 687 * 17],
    ['dtdb.c', 'fairhd[787][3]', FAIRHEAD, 787 * 3],
    ['s06.c', 'sp[]', locator.POLYNOMIAL, 6],
    ['s06.c', 's0[]', locator.TERMS_0, 33 * 10],
    ['s06.c', 's1[]', locator.TERMS_1, 3 * 10],
    ['s06.c', 's2[]', locator.TERMS_2, 25 * 10],
    ['s06.c', 's3[]', locator.TERMS_3, 4 * 10],
    ['s06.c', 's4[]', locator.TERMS_4, 1 * 10],
  ];
  for (const [file, declaration, translated, length] of tables) {
    const original = tableFromC(file, declaration);
    assert.equal(original.length, length, `${file} ${declaration}`);
    assert.deepEqual([...translated], original, `${file} ${declaration}`);
  }
});
