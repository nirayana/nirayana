// SPDX-License-Identifier: MIT
// Structural specification tests; synthetic polynomials are not astronomy keys.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Instant, InvalidSPKError, KernelCoverage, SPK, SPKCoverageError, SPKError, SPKPathError, UnsupportedSPKError, type SPKSegment } from 'nirayana';

type Segment = readonly [target: number, center: number, kind: number, coefficients: number[][]];
const STANDARD: Segment[] = [[301, 3, 2, [[1, 2, 3, 4], [0, 0, 0, 0], [7, 0, 0, 0]]]];

/** Build small DAF records directly from the published NAIF layout. */
function syntheticSpk(segments: Segment[] = STANDARD, little = true): Uint8Array<ArrayBuffer> {
  const arrays = segments.map(([, , , coefficients]) => {
    const words = [0, 20].flatMap((midpoint) => [midpoint, 10, ...coefficients.flat()]);
    return [...words, -10, 20, 2 + coefficients.flat().length, 2];
  });
  const total = arrays.reduce((sum, words) => sum + words.length, 0);
  const bytes = new Uint8Array(3072 + Math.ceil(total / 128) * 1024);
  const view = new DataView(bytes.buffer);
  const write = (at: number, value: string): void => bytes.set([...value].map((c) => c.charCodeAt(0)), at);
  write(0, 'DAF/SPK ');
  view.setInt32(8, 2, little);
  view.setInt32(12, 6, little);
  [2, 2, 385 + total].forEach((value, index) => view.setInt32(76 + 4 * index, value, little));
  write(88, little ? 'LTL-IEEE' : 'BIG-IEEE');
  write(699, 'FTPSTR:\r:\n:\r\n:\r\x00:\x81:\x10\xce:ENDFTP');
  view.setFloat64(1040, segments.length, little);
  let first = 385;
  arrays.forEach((words, index) => {
    const [target, center, kind] = segments[index]!;
    const at = 1048 + index * 40;
    view.setFloat64(at, -10, little);
    view.setFloat64(at + 8, 30, little);
    [target, center, 1, kind, first, first + words.length - 1]
      .forEach((value, field) => view.setInt32(at + 16 + 4 * field, value, little));
    write(2048 + index * 40, 'STRUCTURAL POLYNOMIAL'.padEnd(40));
    words.forEach((word, offset) => view.setFloat64((first - 1 + offset) * 8, word, little));
    first += words.length;
  });
  return bytes;
}

const close = (actual: number, expected: number): void =>
  assert.ok(Math.abs(actual - expected) <= 1e-14 * Math.max(1, Math.abs(expected)), `${actual} != ${expected}`);
const constant = (value: number): number[][] => [[value], [0], [0]];

test('type 2 polynomials and record endpoints in both byte orders', () => {
  for (const little of [true, false]) {
    const kernel = new SPK(syntheticSpk(STANDARD, little));
    assert.equal(kernel.byteOrder, little ? 'little' : 'big');
    assert.equal(kernel.segments[0]!.name, 'STRUCTURAL POLYNOMIAL');
    for (const seconds of [-10, -7.5, 0, 9, 10, 20, 30]) {
      const x = (seconds - (seconds < 10 ? 0 : 20)) / 10;
      const { position, velocity } = kernel.state(301, 3, seconds);
      close(position[0], 16 * x ** 3 + 6 * x ** 2 - 10 * x - 2);
      close(velocity[0], (48 * x ** 2 + 12 * x - 10) / 10);
      assert.deepEqual([position[1], position[2], velocity[1], velocity[2]], [0, 7, 0, 0]);
    }
    assert.ok(kernel.state(301, 3, 9.999999999999998).position[0] > 9.9);
    assert.equal(kernel.state(301, 3, 10).position[0], -2);
    for (const seconds of [-10.000000000000002, 30.000000000000004, NaN, Infinity]) {
      assert.throws(() => kernel.state(301, 3, seconds), SPKCoverageError);
    }
  }
});

test('type 3 uses the stored velocity', () => {
  const coefficients = [[1, 2], [3, 4], [5, 6], [11, 12], [13, 14], [15, 16]];
  for (const little of [true, false]) {
    const kernel = new SPK(syntheticSpk([[1, 0, 3, coefficients]], little));
    for (const [seconds, x] of [[-10, -1], [0, 0], [30, 1]] as const) {
      const { position, velocity } = kernel.state(1, 0, seconds);
      assert.deepEqual([...position, ...velocity], coefficients.map(([a, b]) => a! + b! * x));
    }
  }
});

test('common ancestor, later-segment priority and path errors', () => {
  const segments: Segment[] = [[301, 3, 2, constant(2)], [399, 3, 2, constant(-1)], [3, 0, 2, constant(1e18)]];
  let kernel = new SPK(syntheticSpk(segments));
  assert.equal(kernel.state(301, 399).position[0], 3);
  assert.equal(kernel.state(399, 301).position[0], -3);
  assert.deepEqual(kernel.state(555, 555).position, [0, 0, 0]);
  kernel = new SPK(syntheticSpk([...segments, [301, 0, 2, constant(9)]]));
  assert.equal(kernel.state(301, 0).position[0], 9);
  assert.equal(kernel.state(301, 3).position[0], 9 - 1e18);
  assert.throws(() => kernel.state(999, 0), SPKPathError);
  kernel = new SPK(syntheticSpk([[1, 2, 2, constant(1)], [2, 1, 2, constant(1)]]));
  assert.throws(() => kernel.state(1, 0), SPKPathError);
});

test('malformed, truncated and unsupported files are rejected', () => {
  const alter = (change: (view: DataView, bytes: Uint8Array) => void): Uint8Array => {
    const bytes = syntheticSpk();
    change(new DataView(bytes.buffer), bytes);
    return bytes;
  };
  const integers = [[8, 3], [76, 99], [80, 3], [84, 999999], [1080, -1], [1084, 999999]] as const;
  const doubles = [[1024, 2], [1032, 1], [1040, 26], [1040, NaN], [1048, 31], [3072, 1], [3080, 0], [3320, 3.5]] as const;
  for (const [at, value] of integers) {
    assert.throws(() => new SPK(alter((view) => view.setInt32(at, value, true))), InvalidSPKError);
  }
  for (const [at, value] of doubles) {
    assert.throws(() => new SPK(alter((view) => view.setFloat64(at, value, true))), InvalidSPKError);
  }
  for (const [at, value] of [[1072, 2], [1076, 20]] as const) {
    assert.throws(() => new SPK(alter((view) => view.setInt32(at, value, true))), UnsupportedSPKError);
  }
  assert.throws(() => new SPK(alter((_, bytes) => { bytes[0] = 66; })), InvalidSPKError);
  assert.throws(() => new SPK(alter((_, bytes) => { bytes[699] = 88; })), InvalidSPKError);
  const whole = syntheticSpk();
  for (const length of [0, 8, 1024, 2048, whole.length - 1]) {
    assert.throws(() => new SPK(whole.slice(0, length)), InvalidSPKError);
  }
  const kernel = new SPK(alter((view) => view.setFloat64(3088, Infinity, true)));
  assert.throws(() => kernel.state(301, 3), InvalidSPKError);
  assert.throws(() => new SPK('path' as unknown as ArrayBuffer), SPKError);
});

test('kernel coverage merges adjacent segments and keeps gaps', () => {
  const segments = [[1, 0, 10], [1, 10, 20], [1, 30, 40], [2, 5, 35]]
    .map(([target, startSeconds, endSeconds]) => ({ target, startSeconds, endSeconds }) as SPKSegment);
  assert.deepEqual(KernelCoverage.fromSegments(segments).intervals,
    [{ startSeconds: 5, endSeconds: 20 }, { startSeconds: 30, endSeconds: 35 }]);
  assert.throws(() => KernelCoverage.fromSegments([]), InvalidSPKError);
});

test('explicit coverage intervals must be finite, ascending and separate', () => {
  const make = (...pairs: [number, number][]): KernelCoverage =>
    new KernelCoverage(pairs.map(([startSeconds, endSeconds]) => ({ startSeconds, endSeconds })));
  assert.equal(make([0, 10], [20, 20]).intervals.length, 2);
  assert.throws(() => make(), SPKError);
  for (const bad of [[NaN, 1], [0, Infinity], [2, 1]] as [number, number][]) assert.throws(() => make(bad), SPKError);
  for (const [first, second] of [[[20, 30], [0, 10]], [[0, 10], [5, 20]], [[0, 10], [10, 20]]] as [number, number][][]) {
    assert.throws(() => make(first!, second!), SPKError);
  }
  const holed = [{ startSeconds: 0, endSeconds: 10 }];
  holed[2] = { startSeconds: 20, endSeconds: 30 };
  for (const value of [null, undefined, {}, 'x', [null], new Array(1), holed]) assert.throws(() => new KernelCoverage(value as never), SPKError);
});

test('coverage beyond the calendar is reported in seconds, still as a coverage error', () => {
  const coverage = new KernelCoverage([{ startSeconds: 1e15, endSeconds: 2e15 }]);
  assert.equal(coverage.description, '1000000000000000 TDB seconds through 2000000000000000 TDB seconds');
  assert.throws(() => coverage.require(new Instant(2451545)), SPKCoverageError);
});

test('segment data may not overlap the name record', () => {
  // Moving the summary to record 3 makes record 4, the first data record, its name record.
  const bytes = syntheticSpk([...STANDARD, [10, 0, 2, constant(1)]]);
  const moved = new Uint8Array(bytes.length + 1024);
  moved.set(bytes.subarray(0, 1024));
  moved.set(bytes.subarray(1024, 2048), 2048);
  moved.set(bytes.subarray(3072), 3072);
  const view = new DataView(moved.buffer);
  view.setInt32(76, 3, true);
  view.setInt32(80, 3, true);
  assert.throws(() => new SPK(moved), /overlaps DAF metadata/);
});

test('the snapshot is isolated from its input and accepts offset views', () => {
  const original = syntheticSpk();
  const padded = new Uint8Array(original.length + 3);
  padded.set(original, 3);
  const expected = new SPK(original.buffer).state(301, 3);
  const kernel = new SPK(padded.subarray(3));
  padded.fill(0);
  assert.deepEqual(kernel.state(301, 3), expected);
  assert.equal(kernel.storageByteLength, original.length);
});

test('data already transferred elsewhere is an SPKError', () => {
  for (const pick of [(bytes: Uint8Array<ArrayBuffer>) => bytes, (bytes: Uint8Array<ArrayBuffer>) => bytes.buffer]) {
    const bytes = syntheticSpk();
    const data = pick(bytes);
    structuredClone(bytes.buffer, { transfer: [bytes.buffer] });
    assert.throws(() => new SPK(data), (error) => error instanceof SPKError && error.cause instanceof TypeError);
  }
});
