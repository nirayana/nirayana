// SPDX-License-Identifier: MIT
// Geometric type 2/3 SPK reader, derived from the NAIF SPK and DAF specifications.
import { dateLabel } from './coverage.js';
import {
  InvalidSPKError, SPKCoverageError, SPKError, SPKPathError, UnsupportedSPKError,
} from './errors.js';
import { add, subtract, type Vector3 } from './math.js';

/** Cartesian position in km and velocity in km/s, in J2000 axes. */
export interface StateVector {
  readonly position: Vector3;
  readonly velocity: Vector3;
}

export interface SPKSegment {
  readonly startSeconds: number;
  readonly endSeconds: number;
  readonly target: number;
  readonly center: number;
  readonly frame: number;
  readonly dataType: 2 | 3;
  readonly firstAddress: number;
  readonly lastAddress: number;
  readonly initialEpoch: number;
  readonly intervalLength: number;
  readonly recordSize: number;
  readonly recordCount: number;
  readonly name: string;
}

export type ByteOrder = 'little' | 'big';

const ORIGIN: Vector3 = Object.freeze([0.0, 0.0, 0.0] as const);
const ZERO: StateVector = Object.freeze({ position: ORIGIN, velocity: ORIGIN });
const HOST_ORDER: ByteOrder = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1 ? 'little' : 'big';
const TRANSFER_MARKER = 'FTPSTR:\r:\n:\r\n:\r\x00:\x81:\x10\xce:ENDFTP';

export function addStates(a: StateVector, b: StateVector): StateVector {
  return { position: add(a.position, b.position), velocity: add(a.velocity, b.velocity) };
}

export function subtractStates(a: StateVector, b: StateVector): StateVector {
  return { position: subtract(a.position, b.position), velocity: subtract(a.velocity, b.velocity) };
}

function integer(value: number, maximum: number, label: string): number {
  if (!Number.isInteger(value) || value < 0 || value > maximum) {
    throw new InvalidSPKError(`invalid integer ${label} in DAF metadata`);
  }
  return value;
}

function text(bytes: Uint8Array, start: number, end: number): string {
  let result = '';
  for (let index = start; index < end; index++) result += String.fromCharCode(bytes[index]!);
  return result;
}

function trimPadding(value: string): string {
  let end = value.length;
  while (end > 0 && (value[end - 1] === ' ' || value[end - 1] === '\0')) end--;
  return value.slice(0, end);
}

/** Copy the input so later caller writes cannot reach the snapshot. */
function snapshot(data: ArrayBuffer | Uint8Array): Uint8Array<ArrayBuffer> {
  // Class tags, unlike instanceof, also accept bytes made in another realm (an iframe, a VM context).
  const kind = Object.prototype.toString.call(data);
  if (kind !== '[object ArrayBuffer]' && kind !== '[object Uint8Array]') {
    throw new SPKError('SPK data must be an ArrayBuffer or Uint8Array');
  }
  // The constructor copies a typed array but only wraps a buffer; Buffer.slice would share memory.
  try {
    return new Uint8Array(ArrayBuffer.isView(data) ? data : data.slice(0));
  } catch (cause) {
    // For example, a buffer already transferred to a worker.
    const error = new SPKError(`cannot copy SPK data: ${cause instanceof Error ? cause.message : String(cause)}`);
    error.cause = cause;
    throw error;
  }
}

interface ParsedFile {
  readonly byteOrder: ByteOrder;
  readonly segments: readonly SPKSegment[];
}

function parse(bytes: Uint8Array<ArrayBuffer>): ParsedFile {
  if (bytes.length < 3072 || bytes.length % 1024 !== 0) {
    throw new InvalidSPKError('SPK is truncated: expected complete 1024-byte DAF records');
  }
  if (text(bytes, 0, 8) !== 'DAF/SPK ') {
    throw new InvalidSPKError('expected a DAF/SPK file identification record');
  }
  const format = trimPadding(text(bytes, 88, 96));
  if (format !== 'LTL-IEEE' && format !== 'BIG-IEEE') {
    throw new UnsupportedSPKError('SPK must use LTL-IEEE or BIG-IEEE binary format');
  }
  const little = format === 'LTL-IEEE';
  const view = new DataView(bytes.buffer);
  const int = (offset: number): number => view.getInt32(offset, little);
  const double = (offset: number): number => view.getFloat64(offset, little);
  if (int(8) !== 2 || int(12) !== 6) {
    throw new InvalidSPKError('SPK requires descriptor dimensions ND=2 and NI=6');
  }
  const marker = text(bytes, 699, 727);
  if (marker !== TRANSFER_MARKER && marker !== '\0'.repeat(28) && marker !== ' '.repeat(28)) {
    throw new InvalidSPKError('DAF transfer validation bytes are damaged');
  }
  const first = int(76);
  const last = int(80);
  const free = int(84);
  const recordTotal = bytes.length / 1024;
  if (!(2 <= first && first < recordTotal && 2 <= last && last < recordTotal
      && 385 <= free && free <= bytes.length / 8 + 1)) {
    throw new InvalidSPKError('DAF summary or free-address pointer is outside the file');
  }
  const segments: SPKSegment[] = [];
  const reserved = new Set<number>();
  for (let record = 1; record < first; record++) reserved.add(record);
  let current = first;
  let previous = 0;
  while (current !== 0) {
    if (current < first || current >= recordTotal || reserved.has(current)) {
      throw new InvalidSPKError('DAF summary chain is cyclic or points outside the file');
    }
    reserved.add(current);
    reserved.add(current + 1);
    const offset = (current - 1) * 1024;
    const next = integer(double(offset), recordTotal, 'next summary');
    const prior = integer(double(offset + 8), recordTotal, 'previous summary');
    const count = integer(double(offset + 16), 25, 'summary count');
    if (prior !== previous) throw new InvalidSPKError('DAF summary backward link is inconsistent');
    for (let index = 0; index < count; index++) {
      const at = offset + 24 + index * 40;
      const nameAt = offset + 1024 + index * 40;
      segments.push(parseSegment(double, int, at, free, trimPadding(text(bytes, nameAt, nameAt + 40))));
    }
    previous = current;
    current = next;
  }
  if (previous !== last) throw new InvalidSPKError('DAF final summary pointer is inconsistent');
  checkOverlap(segments, reserved);
  return { byteOrder: little ? 'little' : 'big', segments: Object.freeze(segments) };
}

function parseSegment(double: (offset: number) => number, int: (offset: number) => number,
                      at: number, free: number, name: string): SPKSegment {
  const startSeconds = double(at);
  const endSeconds = double(at + 8);
  const [target, center, frame, dataType, firstAddress, lastAddress] =
    [16, 20, 24, 28, 32, 36].map((delta) => int(at + delta)) as [number, number, number, number, number, number];
  if (!(Number.isFinite(startSeconds) && Number.isFinite(endSeconds) && startSeconds <= endSeconds)) {
    throw new InvalidSPKError('segment coverage must be finite and ordered');
  }
  if (target === center) throw new InvalidSPKError('an SPK segment target must differ from its center');
  if (dataType !== 2 && dataType !== 3) {
    throw new UnsupportedSPKError(`SPK type ${dataType} is unsupported; use type 2 or 3`);
  }
  if (frame !== 1) throw new UnsupportedSPKError(`SPK frame ${frame} is unsupported; use J2000 frame 1`);
  const length = lastAddress - firstAddress + 1;
  if (!(1 <= firstAddress && firstAddress <= lastAddress && lastAddress < free && length >= 9)) {
    throw new InvalidSPKError('segment array addresses are outside allocated data');
  }
  const directory = (lastAddress - 4) * 8;
  const initialEpoch = double(directory);
  const intervalLength = double(directory + 8);
  const recordSize = integer(double(directory + 16), length, 'record size');
  const recordCount = integer(double(directory + 24), length, 'record count');
  const dimensions = dataType === 2 ? 3 : 6;
  if (recordSize < dimensions + 2 || (recordSize - 2) % dimensions !== 0 || recordCount < 1
      || recordSize * recordCount + 4 !== length) {
    throw new InvalidSPKError('SPK directory dimensions do not match its array');
  }
  const terminal = initialEpoch + intervalLength * recordCount;
  if (!(Number.isFinite(initialEpoch) && Number.isFinite(intervalLength) && intervalLength > 0
      && Number.isFinite(terminal) && initialEpoch <= startSeconds && endSeconds <= terminal)) {
    throw new InvalidSPKError('SPK directory does not cover the segment time interval');
  }
  for (let record = 0; record < recordCount; record++) {
    const recordAt = (firstAddress - 1 + record * recordSize) * 8;
    const midpoint = double(recordAt);
    const radius = double(recordAt + 8);
    const expected = initialEpoch + (record + 0.5) * intervalLength;
    const tolerance = Math.max(1.0, Math.abs(expected), intervalLength) * 8.0 * Number.EPSILON;
    if (!Number.isFinite(midpoint) || !Number.isFinite(radius) || radius <= 0
        || Math.abs(midpoint - expected) > tolerance
        || Math.abs(2.0 * radius - intervalLength) > tolerance) {
      throw new InvalidSPKError('SPK record midpoint or radius disagrees with its directory');
    }
  }
  return Object.freeze({
    startSeconds, endSeconds, target, center, frame, dataType, firstAddress, lastAddress,
    initialEpoch, intervalLength, recordSize, recordCount, name,
  });
}

function checkOverlap(segments: readonly SPKSegment[], reserved: ReadonlySet<number>): void {
  let priorEnd = 0;
  for (const segment of [...segments].sort((a, b) => a.firstAddress - b.firstAddress)) {
    if (segment.firstAddress <= priorEnd) throw new InvalidSPKError('SPK segment arrays overlap');
    priorEnd = segment.lastAddress;
    const startRecord = Math.floor((segment.firstAddress - 1) / 128) + 1;
    const endRecord = Math.floor((segment.lastAddress - 1) / 128) + 1;
    for (const record of reserved) {
      if (startRecord <= record && record <= endRecord) {
        throw new InvalidSPKError('SPK data array overlaps DAF metadata');
      }
    }
  }
}

/** View the snapshot as host-order doubles, reversing each word in place if needed. */
function hostWords(bytes: Uint8Array<ArrayBuffer>, order: ByteOrder): Float64Array {
  if (order !== HOST_ORDER) {
    for (let at = 0; at < bytes.length; at += 8) bytes.subarray(at, at + 8).reverse();
  }
  return new Float64Array(bytes.buffer);
}

/** An immutable snapshot of a single SPK file held in memory. */
export class SPK {
  /** Byte order of the source file. */
  readonly byteOrder: ByteOrder;
  readonly segments: readonly SPKSegment[];
  readonly #words: Float64Array;
  readonly #segmentsByTarget: ReadonlyMap<number, readonly SPKSegment[]>;

  constructor(data: ArrayBuffer | Uint8Array) {
    const bytes = snapshot(data);
    const { byteOrder, segments } = parse(bytes);
    this.byteOrder = byteOrder;
    this.segments = segments;
    this.#words = hostWords(bytes, byteOrder);
    const index = new Map<number, SPKSegment[]>();
    for (const segment of segments) {
      const group = index.get(segment.target);
      if (group) group.push(segment);
      else index.set(segment.target, [segment]);
    }
    this.#segmentsByTarget = index;
    Object.freeze(this);
  }

  /** Exact size of the retained coefficient store. */
  get storageByteLength(): number {
    return this.#words.byteLength;
  }

  /** Evaluate one segment, including both coverage endpoints. */
  segmentState(segment: SPKSegment, tdbSeconds: number): StateVector {
    const own = this.segments.find((item) => item === segment
      || (Object.keys(item) as (keyof SPKSegment)[]).every((key) => item[key] === segment?.[key]));
    if (own === undefined) throw new InvalidSPKError('segment does not belong to this SPK');
    return this.#evaluate(own, tdbSeconds);
  }

  #evaluate(segment: SPKSegment, tdbSeconds: number): StateVector {
    if (!Number.isFinite(tdbSeconds)) throw new SPKCoverageError('TDB seconds must be finite');
    if (!(segment.startSeconds <= tdbSeconds && tdbSeconds <= segment.endSeconds)) {
      throw new SPKCoverageError(`date outside target ${segment.target} coverage `
        + `${dateLabel(segment.startSeconds)} through ${dateLabel(segment.endSeconds)}`);
    }
    const words = this.#words;
    const { recordSize, recordCount } = segment;
    const base = segment.firstAddress - 1;
    let record = Math.min(Math.floor((tdbSeconds - segment.initialEpoch) / segment.intervalLength), recordCount - 1);
    // Large INIT subtraction can round across a boundary. Raw record epochs
    // keep full-file and subset selection identical, including adjacent floats.
    while (record > 0) {
      const at = base + record * recordSize;
      if (tdbSeconds >= words[at]! - words[at + 1]!) break;
      record -= 1;
    }
    while (record + 1 < recordCount) {
      const at = base + record * recordSize;
      if (tdbSeconds < words[at]! + words[at + 1]!) break;
      record += 1;
    }
    const at = base + record * recordSize;
    for (let index = at; index < at + recordSize; index++) {
      if (!Number.isFinite(words[index]!)) {
        throw new InvalidSPKError('SPK record contains non-finite coefficients');
      }
    }
    const radius = words[at + 1]!;
    const x = (tdbSeconds - words[at]!) / radius;
    const dimensions = segment.dataType === 2 ? 3 : 6;
    const size = (recordSize - 2) / dimensions;
    const values = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0] as [number, number, number, number, number, number];
    const twiceX = 2.0 * x;
    for (let component = 0; component < dimensions; component++) {
      // Clenshaw recurrence for the polynomial and its derivative with respect to x.
      const start = at + 2 + component * size;
      let b1 = 0.0;
      let b2 = 0.0;
      let d1 = 0.0;
      let d2 = 0.0;
      for (let k = size - 1; k > 0; k--) {
        const b0 = ((twiceX * b1) - b2) + words[start + k]!;
        const d0 = ((2.0 * b1) + (twiceX * d1)) - d2;
        b2 = b1;
        b1 = b0;
        d2 = d1;
        d1 = d0;
      }
      values[component] = ((x * b1) - b2) + words[start]!;
      if (dimensions === 3) values[component + 3] = ((b1 + (x * d1)) - d2) / radius;
    }
    return { position: [values[0], values[1], values[2]], velocity: [values[3], values[4], values[5]] };
  }

  /** The last covering segment in file order has priority. */
  #active(target: number, tdbSeconds: number): SPKSegment | undefined {
    const group = this.#segmentsByTarget.get(target);
    if (group === undefined) return undefined;
    for (let index = group.length - 1; index >= 0; index--) {
      const segment = group[index]!;
      if (segment.startSeconds <= tdbSeconds && tdbSeconds <= segment.endSeconds) return segment;
    }
    return undefined;
  }

  /** Return the geometric target-minus-center state in J2000 axes. */
  state(target: number, center = 0, tdbSeconds = 0.0): StateVector {
    if (!Number.isFinite(tdbSeconds)) throw new SPKCoverageError('TDB seconds must be finite');
    if (target === center) return ZERO;
    const targetPath = new Map<number, StateVector>([[target, ZERO]]);
    let body = target;
    let accumulated = ZERO;
    for (let segment = this.#active(body, tdbSeconds); segment; segment = this.#active(body, tdbSeconds)) {
      accumulated = addStates(accumulated, this.#evaluate(segment, tdbSeconds));
      body = segment.center;
      if (targetPath.has(body)) throw new SPKPathError(`cycle in SPK body chain at target ${body}`);
      targetPath.set(body, accumulated);
      if (body === center) return accumulated;
    }
    body = center;
    accumulated = ZERO;
    const visited = new Set<number>();
    for (;;) {
      const joined = targetPath.get(body);
      if (joined) return subtractStates(joined, accumulated);
      if (visited.has(body)) throw new SPKPathError(`cycle in SPK body chain at target ${body}`);
      visited.add(body);
      const segment = this.#active(body, tdbSeconds);
      if (segment === undefined) throw this.#unreachable(target, center, tdbSeconds);
      accumulated = addStates(accumulated, this.#evaluate(segment, tdbSeconds));
      body = segment.center;
    }
  }

  #unreachable(target: number, center: number, tdbSeconds: number): SPKError {
    for (const endpoint of [target, center]) {
      const available = this.#segmentsByTarget.get(endpoint) ?? [];
      if (available.length > 0 && this.#active(endpoint, tdbSeconds) === undefined) {
        const lower = Math.min(...available.map((segment) => segment.startSeconds));
        const upper = Math.max(...available.map((segment) => segment.endSeconds));
        return new SPKCoverageError(`no coverage for target ${endpoint} at ${tdbSeconds}; `
          + `supported interval envelope ${dateLabel(lower)} through ${dateLabel(upper)}`);
      }
    }
    return new SPKPathError(`no SPK path from target ${target} to center ${center} at ${tdbSeconds}`);
  }
}
