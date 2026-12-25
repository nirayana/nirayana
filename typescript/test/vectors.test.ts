// SPDX-License-Identifier: MIT
// One test per shared vector file. A withheld file, or a row outside the committed subset, is a visible skip.
// A file missing from disk but not the manifest fails, and so does any row that full DE440 leaves out.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { ConstantDeltaT, Instant } from 'nirayana';
import { fullKernel, subset, VECTORS } from './fixtures.ts';
import { covered, evaluateRow, type Measurement, type Row } from './vectorRunner.ts';

// Listed here as well as in the manifest, so that a file withheld from both still shows as a skip.
const FILES = [
  'calendar-horizons', 'eclipses-canon', 'events-horizons', 'm1-calendar-reference', 'm1-delta-t-reference',
  'm2-ayanamsa-reference', 'm2-pipeline-reference', 'm2-positions-parity', 'm2-positions-reference',
  'm3-angles-horizons', 'm3-angles-reference', 'm3-heliocentric-horizons', 'm3-sidereal-horizons',
  'm3-sidereal-positions-reference', 'm3-sidereal-time-reference', 'm4-ayanamsas-reference', 'm4-events-reference',
  'm5-lunar-reference', 'm5-solar-reference', 'positions-horizons-full', 'positions-horizons', 'spk-testpo',
].map((name) => `${name}.jsonl`);

interface Entry {
  readonly name: string;
  readonly sha256: string;
  readonly rows: number;
  readonly validation_set: string;
  readonly profile: string;
}

const manifest: Entry[] = JSON.parse(readFileSync(join(VECTORS, 'manifest.json'), 'utf8')).files;
const full = fullKernel();
const ephemeris = full ?? subset;

function summarize(items: readonly Measurement[]): string[] {
  const groups = new Map<string, Measurement[]>();
  for (const item of items) {
    const key = `${item.fn} ${item.unit}${item.informational ? ' [informational]' : ''}`;
    groups.set(key, [...(groups.get(key) ?? []), item]);
  }
  return [...groups].map(([key, group]) => {
    const worst = Math.max(...group.map((item) => item.error));
    const beyond = group.filter((item) => item.error > item.tolerance).length;
    return `${key}: ${group.length} values, maximum error ${worst.toPrecision(4)}, ${beyond} beyond bound`;
  });
}

test('the manifest, the disk and this test list the same vector files', () => {
  const present = readdirSync(VECTORS).filter((name) => name.endsWith('.jsonl'));
  assert.ok(manifest.length > 0, 'the manifest is empty');
  for (const name of present) {
    assert.ok(FILES.includes(name), `${name} is not listed in this test`);
    assert.ok(manifest.some((entry) => entry.name === name), `${name} is not in the manifest`);
  }
  for (const { name } of manifest) {
    assert.ok(FILES.includes(name), `${name} is not listed in this test`);
    assert.ok(present.includes(name), `${name} is in the manifest but missing from disk`);
  }
});

test('the runner rejects perturbed expectations and unknown functions', () => {
  const at = { ut_jd: 2451545.0 };
  const conventions = { delta_t_model: { kind: 'constant', seconds: 64 } };
  const instant = new Instant(2451545.0, new ConstantDeltaT(64));
  const row = (fn: string, input: object, expect: object): Row =>
    ({ id: 'control', fn, input: { ...at, ...input }, expect: { ...expect }, conventions });
  const failed = (value: Row): boolean =>
    evaluateRow(value, subset, 'standard').some((item) => !item.informational && item.error > item.tolerance);
  const { longitude } = subset.position('mars', instant);
  const hours = instant.siderealTime();
  assert.equal(failed(row('position', { body: 'mars' }, { longitude: longitude + 360 })), false);
  assert.equal(failed(row('position', { body: 'mars' }, { longitude: longitude + 0.1 / 3600 })), true);
  assert.equal(failed(row('sidereal_time', {}, { hours: hours + 0.02 / 3600 })), true);
  assert.equal(failed(row('angles', { latitude: 45, longitude: 0 }, { error: 'polar_location' })), true);
  assert.throws(() => evaluateRow(row('unknown', {}, {}), subset, 'standard'), /unsupported/);
  assert.throws(() => evaluateRow(row('position', { body: 'mars' }, {}), subset, 'standard'), /empty/);
});

for (const name of FILES) {
  const path = join(VECTORS, name);
  const entry = manifest.find((item) => item.name === name);
  test(`vectors: ${name}`, { skip: !entry && !existsSync(path) && `NOT RUN: ${name} is withheld` }, async (t) => {
    assert.ok(entry, `${name} is not in the manifest`);
    const raw = readFileSync(path);
    assert.equal(createHash('sha256').update(raw).digest('hex'), entry.sha256, 'vector file hash');
    const rows = raw.toString('utf8').split('\n').filter((line) => line.trim() !== '')
      .map((line) => ({ validation_set: entry.validation_set, ...JSON.parse(line) }) as Row);
    assert.equal(rows.length, entry.rows, 'vector row count');
    const selected = rows.filter((row) => covered(row, ephemeris));
    const omitted = rows.length - selected.length;
    if (full) assert.equal(omitted, 0, 'full DE440 must cover every row');

    await t.test(`${selected.length} of ${rows.length} rows evaluated`,
      { skip: selected.length === 0 && 'NOT RUN: no row is covered by this kernel' }, (t) => {
        const items: Measurement[] = [];
        const failures: string[] = [];
        const failedRows = new Set<string>();
        for (const row of selected) {
          let measured: Measurement[] = [];
          try {
            measured = evaluateRow(row, ephemeris, entry.profile);
            assert.ok(measured.length > 0, 'no measurement');
          } catch (error) {
            failures.push(`${row.id}: ${String(error)}`);
            failedRows.add(row.id);
          }
          for (const item of measured) {
            const enforced = !item.informational && !(item.error <= item.tolerance);
            if (enforced || !Number.isFinite(item.error)) {
              failures.push(`${item.id}: ${item.error} ${item.unit}, bound ${item.tolerance}`);
              failedRows.add(row.id);
            }
          }
          items.push(...measured);
        }
        t.diagnostic(`${name}: ${selected.length - failedRows.size} passed, ${failedRows.size} failed, `
          + `${omitted} not run; ${full ? 'full DE440' : 'committed subset'}`);
        for (const line of summarize(items)) t.diagnostic(line);
        assert.deepEqual(failures.slice(0, 20), [], `${failures.length} failures`);
      });
    if (omitted > 0) {
      await t.test(`${omitted} rows outside the committed subset`, { skip: 'NOT RUN: these rows need full DE440' });
    }
  });
}
