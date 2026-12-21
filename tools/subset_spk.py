# SPDX-License-Identifier: MIT
"""Write a lossless type 2/3 SPK subset using NAIF DAF/SPK specifications."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import tempfile

DEFAULT_TARGETS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 199, 299, 301, 399)
J2000 = 2451545.0
DAY_SECONDS = 86400.0


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    target: int
    center: int
    frame: int
    kind: int
    first: int
    last: int
    name: bytes


def read_segments(data: bytes) -> tuple[str, tuple[Segment, ...]]:
    """Decode DAF summaries, rejecting invalid records and address ranges."""
    if len(data) < 1024 or len(data) % 1024 or data[:8] != b"DAF/SPK ":
        raise ValueError("input must be a complete binary DAF/SPK file")
    formats = {b"LTL-IEEE": "<", b"BIG-IEEE": ">"}
    order = formats.get(bytes(data[88:96]))
    if order is None:
        raise ValueError("unsupported DAF numeric format; expected IEEE binary64")
    if struct.unpack_from(order + "ii", data, 8) != (2, 6):
        raise ValueError("SPK requires DAF summary dimensions ND=2, NI=6")
    marker = b"FTPSTR:\r:\n:\r\n:\r\x00:\x81:\x10\xce:ENDFTP"
    if data[699:727] not in (marker, bytes(28), b" " * 28):
        raise ValueError("DAF transfer validation bytes are damaged")
    record, tail, free = struct.unpack_from(order + "iii", data, 76)
    record_count = len(data) // 1024
    if not (2 <= record < record_count and 2 <= tail < record_count):
        raise ValueError("DAF summary address is outside the file")
    if not 385 <= free <= len(data) // 8 + 1:
        raise ValueError("DAF first-free address is outside the file")
    seen = set()
    reserved = set(range(1, record))
    previous = 0
    segments = []
    while record:
        if record in seen or record in reserved or record < 2 or record * 1024 + 1024 > len(data):
            raise ValueError("invalid DAF summary chain")
        seen.add(record)
        reserved.update((record, record + 1))
        offset = (record - 1) * 1024
        forward, backward, count = struct.unpack_from(order + "ddd", data, offset)
        if not all(math.isfinite(x) and x == int(x) for x in (forward, backward, count)):
            raise ValueError("DAF summary control values must be finite integers")
        if backward != previous or not 0 <= count <= 25:
            raise ValueError("invalid DAF summary count or backward link")
        for index in range(int(count)):
            values = struct.unpack_from(order + "ddiiiiii", data, offset + 24 + index * 40)
            start, end, target, center, frame, kind, first, last = values
            if not (math.isfinite(start) and math.isfinite(end) and start <= end):
                raise ValueError("invalid SPK segment coverage")
            if not 1 <= first <= last < free:
                raise ValueError("invalid SPK segment addresses")
            name = data[offset + 1024 + index * 40:offset + 1024 + (index + 1) * 40]
            segments.append(Segment(start, end, target, center, frame, kind, first, last, name))
        previous, record = record, int(forward)
    if not segments or previous != tail:
        raise ValueError("empty SPK or invalid final summary record")
    previous_end = 0
    for segment in sorted(segments, key=lambda item: item.first):
        if segment.first <= previous_end:
            raise ValueError("SPK segment arrays overlap")
        previous_end = segment.last
        first_record = (segment.first - 1) // 128 + 1
        last_record = (segment.last - 1) // 128 + 1
        if any(first_record <= item <= last_record for item in reserved):
            raise ValueError("SPK coefficients overlap DAF metadata")
    return order, tuple(segments)


def _directory(data: bytes, order: str, segment: Segment) -> tuple[float, float, int, int]:
    if segment.kind not in (2, 3):
        raise ValueError(f"target {segment.target}: SPK type {segment.kind} is unsupported; only 2 and 3 can be subset")
    if segment.last - segment.first + 1 < 4:
        raise ValueError("segment is too short to contain a record directory")
    epoch, interval, size, count = struct.unpack_from(order + "dddd", data, (segment.last - 4) * 8)
    components = 3 if segment.kind == 2 else 6
    if not all(math.isfinite(x) for x in (epoch, interval, size, count)):
        raise ValueError("non-finite SPK record directory")
    if interval <= 0 or size != int(size) or count != int(count) or count < 1 or size < components + 2:
        raise ValueError("invalid SPK record directory")
    if (int(size) - 2) % components or int(size * count + 4) != segment.last - segment.first + 1:
        raise ValueError("SPK record directory does not match the segment length")
    terminal = epoch + interval * count
    if not math.isfinite(terminal) or epoch > segment.start or terminal < segment.end:
        raise ValueError("SPK directory does not cover its segment descriptor")
    return epoch, interval, int(size), int(count)


def _record_index(data: bytes, order: str, segment: Segment, time: float,
                  epoch: float, interval: float, size: int, count: int) -> int:
    # Subtracting a distant directory epoch can round across a boundary.
    # Correct the estimate using the unchanged per-record midpoint and radius.
    index = min(count - 1, max(0, math.floor((time - epoch) / interval)))
    visited = set()
    while True:
        if index in visited:
            raise ValueError("SPK records do not provide consistent interval boundaries")
        visited.add(index)
        offset = (segment.first - 1 + index * size) * 8
        midpoint, radius = struct.unpack_from(order + "dd", data, offset)
        if not math.isfinite(midpoint) or not math.isfinite(radius) or radius <= 0:
            raise ValueError("SPK record midpoint or radius is invalid")
        if time < midpoint - radius and index > 0:
            index -= 1
        elif time >= midpoint + radius and index < count - 1:
            index += 1
        else:
            return index


def build_subset(data: bytes, start: float, end: float, targets: tuple[int, ...]) -> bytes:
    """Subset inclusive TDB seconds; coefficient records remain byte-identical."""
    if not math.isfinite(start) or not math.isfinite(end) or start >= end:
        raise ValueError("start and end must be finite TDB seconds with start before end")
    if not targets:
        raise ValueError("at least one target ID is required")
    order, segments = read_segments(data)
    selected = [segment for segment in segments if segment.target in targets and segment.start <= end and segment.end >= start]
    for target in set(targets):
        coverage = sorted((max(start, item.start), min(end, item.end)) for item in selected if item.target == target)
        cursor = start
        for left, right in coverage:
            if left > cursor:
                break
            cursor = max(cursor, right)
        if not coverage or cursor < end:
            raise ValueError(f"target {target} does not cover the entire requested interval")
    blocks = []
    descriptors = []
    groups = (len(selected) + 24) // 25
    first = (1 + 2 * groups) * 128 + 1
    for segment in selected:
        epoch, interval, size, count = _directory(data, order, segment)
        left, right = max(start, segment.start), min(end, segment.end)
        first_record = _record_index(data, order, segment, left, epoch, interval, size, count)
        last_record = _record_index(data, order, segment, right, epoch, interval, size, count)
        retained = last_record - first_record + 1
        offset = (segment.first - 1 + first_record * size) * 8
        coefficients = data[offset:offset + retained * size * 8]
        for index in range(retained):
            midpoint, radius = struct.unpack_from(order + "dd", coefficients, index * size * 8)
            expected_midpoint = epoch + (first_record + index + 0.5) * interval
            tolerance = max(1.0, abs(expected_midpoint), interval) * 8.0 * math.ulp(1.0)
            if (not math.isfinite(midpoint) or not math.isfinite(radius) or radius <= 0
                    or abs(midpoint - expected_midpoint) > tolerance or abs(2.0 * radius - interval) > tolerance):
                raise ValueError("SPK record midpoint or radius disagrees with its directory")
        directory = struct.pack(order + "dddd", epoch + first_record * interval, interval, float(size), float(retained))
        block = coefficients + directory
        last = first + len(block) // 8 - 1
        descriptors.append((left, right, segment.target, segment.center, segment.frame, segment.kind, first, last, segment.name))
        blocks.append(block)
        first = last + 1
    header = bytearray(data[:1024])
    header[16:76] = b"Nirayana lossless DE440 subset".ljust(60, b" ")
    struct.pack_into(order + "iii", header, 76, 2, 2 + 2 * (groups - 1), first)
    result = bytearray(header)
    for group in range(groups):
        summary = bytearray(1024)
        names = bytearray(b" " * 1024)
        entries = descriptors[group * 25:(group + 1) * 25]
        forward = 2 + 2 * (group + 1) if group + 1 < groups else 0
        backward = 2 + 2 * (group - 1) if group else 0
        struct.pack_into(order + "ddd", summary, 0, float(forward), float(backward), float(len(entries)))
        for index, entry in enumerate(entries):
            struct.pack_into(order + "ddiiiiii", summary, 24 + 40 * index, *entry[:8])
            names[index * 40:(index + 1) * 40] = entry[8]
        result.extend(summary)
        result.extend(names)
    for block in blocks:
        result.extend(block)
    result.extend(b"\0" * (-len(result) % 1024))
    return bytes(result)


def subset(source: Path, destination: Path, start_jd: float, end_jd: float,
           targets: tuple[int, ...] = DEFAULT_TARGETS, max_bytes: int | None = None) -> dict:
    """Write a verified complete subset atomically and return a compact manifest."""
    source, destination = source.resolve(), destination.resolve()
    if source == destination:
        raise ValueError("the subset destination must differ from the source kernel")
    data = source.read_bytes()
    result = build_subset(data, (start_jd - J2000) * DAY_SECONDS, (end_jd - J2000) * DAY_SECONDS, targets)
    repository = Path(__file__).resolve().parents[1]
    if repository in destination.parents:
        fixture_directory = repository / "tests" / "data"
        if destination.parent != fixture_directory:
            raise ValueError("repository kernel subsets must be placed directly in tests/data")
        max_bytes = min(max_bytes or 5000000, 5000000)
    if max_bytes is not None and len(result) > max_bytes:
        raise ValueError(f"subset is {len(result)} bytes, exceeding limit {max_bytes}; use an external cache or a shorter date interval")
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(prefix=".subset-", dir=destination.parent)
    temporary = Path(temp_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(result)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return {"source": source.name, "source_sha256": hashlib.sha256(data).hexdigest(),
            "output": destination.name, "sha256": hashlib.sha256(result).hexdigest(),
            "bytes": len(result), "start_tdb_jd": start_jd, "end_tdb_jd": end_jd,
            "targets": list(targets), "segments": len(read_segments(result)[1])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--start-jd", type=float, required=True, help="inclusive TDB Julian day")
    parser.add_argument("--end-jd", type=float, required=True, help="inclusive TDB Julian day")
    parser.add_argument("--targets", default=",".join(map(str, DEFAULT_TARGETS)), help="comma-separated NAIF target IDs; include needed centres")
    parser.add_argument("--max-bytes", type=int)
    args = parser.parse_args()
    try:
        manifest = subset(args.source, args.destination, args.start_jd, args.end_jd,
                          tuple(int(item) for item in args.targets.split(",")), args.max_bytes)
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
