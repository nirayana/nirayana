# SPDX-License-Identifier: MIT
"""Immutable geometric type 2/3 SPK reader, derived from NAIF specifications."""

from dataclasses import dataclass
import math
from pathlib import Path
import struct
from types import MappingProxyType
from typing import Mapping


class SPKError(ValueError):
    """Base error for malformed files or unavailable geometric states."""


class InvalidSPKError(SPKError):
    """The DAF file or one of its records is invalid."""


class UnsupportedSPKError(SPKError):
    """A file representation, data type or frame is unsupported."""


class SPKCoverageError(SPKError):
    """No segment supplies the requested body and time."""


class SPKPathError(SPKError):
    """The target and center cannot be connected."""


@dataclass(frozen=True, slots=True)
class StateVector:
    """Cartesian position in km and velocity in km/s, in J2000 axes."""

    position: tuple[float, float, float]
    velocity: tuple[float, float, float]

    def __add__(self, other: "StateVector") -> "StateVector":
        return StateVector(tuple(a + b for a, b in zip(self.position, other.position)),
                           tuple(a + b for a, b in zip(self.velocity, other.velocity)))

    def __sub__(self, other: "StateVector") -> "StateVector":
        return StateVector(tuple(a - b for a, b in zip(self.position, other.position)),
                           tuple(a - b for a, b in zip(self.velocity, other.velocity)))


@dataclass(frozen=True, slots=True)
class SPKSegment:
    start_seconds: float
    end_seconds: float
    target: int
    center: int
    frame: int
    data_type: int
    first_address: int
    last_address: int
    initial_epoch: float
    interval_length: float
    record_size: int
    record_count: int
    name: str


def _integer(value: float, maximum: int, label: str) -> int:
    if not math.isfinite(value) or value < 0 or value > maximum or value != math.floor(value):
        raise InvalidSPKError(f"invalid integer {label} in DAF metadata")
    return int(value)


def _clenshaw(coefficients: tuple[float, ...], x: float) -> tuple[float, float]:
    """Evaluate the polynomial and its derivative with respect to x."""
    b1 = b2 = d1 = d2 = 0.0
    twice_x = 2.0 * x
    for k in range(len(coefficients) - 1, 0, -1):
        b0 = ((twice_x * b1) - b2) + coefficients[k]
        d0 = ((2.0 * b1) + (twice_x * d1)) - d2
        b2, b1, d2, d1 = b1, b0, d1, d0
    value = ((x * b1) - b2) + coefficients[0]
    derivative = (b1 + (x * d1)) - d2
    return value, derivative


@dataclass(frozen=True, slots=True, init=False)
class SPK:
    """An immutable snapshot of a single SPK file; safe for concurrent reads."""

    data: bytes
    byte_order: str
    segments: tuple[SPKSegment, ...]
    _segments_by_target: Mapping[int, tuple[SPKSegment, ...]]

    def __init__(self, path: str | Path):
        try:
            data = Path(path).read_bytes()
        except OSError as error:
            raise SPKError(f"cannot read SPK file: {error}") from error
        self._initialize(data)

    @classmethod
    def from_bytes(cls, data: bytes) -> "SPK":
        result = object.__new__(cls)
        result._initialize(bytes(data))
        return result

    def _initialize(self, data: bytes) -> None:
        if hasattr(self, "data"):
            raise InvalidSPKError("SPK snapshots cannot be reinitialized")
        if len(data) < 3072 or len(data) % 1024:
            raise InvalidSPKError("SPK is truncated: expected complete 1024-byte DAF records")
        if data[:8] != b"DAF/SPK ":
            raise InvalidSPKError("expected a DAF/SPK file identification record")
        format_id = data[88:96].rstrip(b" \x00")
        if format_id not in (b"LTL-IEEE", b"BIG-IEEE"):
            raise UnsupportedSPKError("SPK must use LTL-IEEE or BIG-IEEE binary format")
        order = "<" if format_id == b"LTL-IEEE" else ">"
        if struct.unpack_from(order + "2i", data, 8) != (2, 6):
            raise InvalidSPKError("SPK requires descriptor dimensions ND=2 and NI=6")
        marker = b"FTPSTR:\r:\n:\r\n:\r\x00:\x81:\x10\xce:ENDFTP"
        if data[699:727] not in (marker, bytes(28), b" " * 28):
            raise InvalidSPKError("DAF transfer validation bytes are damaged")
        first, last, free = struct.unpack_from(order + "3i", data, 76)
        record_total = len(data) // 1024
        if not (2 <= first < record_total and 2 <= last < record_total and 385 <= free <= len(data) // 8 + 1):
            raise InvalidSPKError("DAF summary or free-address pointer is outside the file")
        segments = []
        seen = set()
        reserved = set(range(1, first))
        current, previous = first, 0
        while current:
            if not (first <= current < record_total) or current in seen or current in reserved:
                raise InvalidSPKError("DAF summary chain is cyclic or points outside the file")
            seen.add(current)
            reserved.update((current, current + 1))
            offset = (current - 1) * 1024
            controls = struct.unpack_from(order + "3d", data, offset)
            next_record = _integer(controls[0], record_total, "next summary")
            prior_record = _integer(controls[1], record_total, "previous summary")
            count = _integer(controls[2], 25, "summary count")
            if prior_record != previous:
                raise InvalidSPKError("DAF summary backward link is inconsistent")
            for index in range(count):
                at = offset + 24 + index * 40
                start, end, target, center, frame, kind, begin, finish = struct.unpack_from(order + "2d6i", data, at)
                if not (math.isfinite(start) and math.isfinite(end) and start <= end):
                    raise InvalidSPKError("segment coverage must be finite and ordered")
                if target == center:
                    raise InvalidSPKError("an SPK segment target must differ from its center")
                if kind not in (2, 3):
                    raise UnsupportedSPKError(f"SPK type {kind} is unsupported; use type 2 or 3")
                if frame != 1:
                    raise UnsupportedSPKError(f"SPK frame {frame} is unsupported; use J2000 frame 1")
                if not (1 <= begin <= finish < free and finish - begin + 1 >= 9):
                    raise InvalidSPKError("segment array addresses are outside allocated data")
                initial, interval, size_value, count_value = struct.unpack_from(order + "4d", data, (finish - 4) * 8)
                size = _integer(size_value, finish - begin + 1, "record size")
                records = _integer(count_value, finish - begin + 1, "record count")
                dimensions = 3 if kind == 2 else 6
                if (size < dimensions + 2 or (size - 2) % dimensions or records < 1
                        or size * records + 4 != finish - begin + 1):
                    raise InvalidSPKError("SPK directory dimensions do not match its array")
                terminal = initial + interval * records
                if not (math.isfinite(initial) and math.isfinite(interval) and interval > 0
                        and math.isfinite(terminal) and initial <= start <= end <= terminal):
                    raise InvalidSPKError("SPK directory does not cover the segment time interval")
                for record in range(records):
                    at_record = (begin - 1 + record * size) * 8
                    midpoint, radius = struct.unpack_from(order + "2d", data, at_record)
                    expected_midpoint = initial + (record + 0.5) * interval
                    tolerance = max(1.0, abs(expected_midpoint), interval) * 8.0 * 2.220446049250313e-16
                    if (not math.isfinite(midpoint) or not math.isfinite(radius) or radius <= 0
                            or abs(midpoint - expected_midpoint) > tolerance
                            or abs(2.0 * radius - interval) > tolerance):
                        raise InvalidSPKError("SPK record midpoint or radius disagrees with its directory")
                name_at = offset + 1024 + index * 40
                name = data[name_at:name_at + 40].decode("ascii", errors="replace").rstrip(" \x00")
                segments.append(SPKSegment(start, end, target, center, frame, kind, begin, finish,
                                           initial, interval, size, records, name))
            previous, current = current, next_record
        if previous != last:
            raise InvalidSPKError("DAF final summary pointer is inconsistent")
        prior_end = 0
        for segment in sorted(segments, key=lambda item: item.first_address):
            if segment.first_address <= prior_end:
                raise InvalidSPKError("SPK segment arrays overlap")
            prior_end = segment.last_address
            start_record = (segment.first_address - 1) // 128 + 1
            end_record = (segment.last_address - 1) // 128 + 1
            if any(start_record <= record <= end_record for record in reserved):
                raise InvalidSPKError("SPK data array overlaps DAF metadata")
        object.__setattr__(self, "data", data)
        object.__setattr__(self, "byte_order", order)
        object.__setattr__(self, "segments", tuple(segments))
        indexed = {}
        for segment in segments:
            indexed.setdefault(segment.target, []).append(segment)
        object.__setattr__(self, "_segments_by_target", MappingProxyType(
            {target: tuple(items) for target, items in indexed.items()}))

    def segment_state(self, segment: SPKSegment, tdb_seconds: float) -> StateVector:
        """Evaluate one segment, including both coverage endpoints."""
        if segment not in self.segments:
            raise InvalidSPKError("segment does not belong to this SPK")
        return self._evaluate_segment(segment, tdb_seconds)

    def _evaluate_segment(self, segment: SPKSegment, tdb_seconds: float) -> StateVector:
        if not math.isfinite(tdb_seconds):
            raise SPKCoverageError("TDB seconds must be finite")
        if not segment.start_seconds <= tdb_seconds <= segment.end_seconds:
            from .coverage import date_label
            raise SPKCoverageError(f"date outside target {segment.target} coverage "
                                   f"{date_label(segment.start_seconds)} through {date_label(segment.end_seconds)}")
        record = min(int(math.floor((tdb_seconds - segment.initial_epoch) / segment.interval_length)),
                     segment.record_count - 1)
        def bounds(index: int) -> tuple[float, float]:
            at = (segment.first_address - 1 + index * segment.record_size) * 8
            midpoint, radius = struct.unpack_from(self.byte_order + "2d", self.data, at)
            return midpoint - radius, midpoint + radius

        # Large INIT subtraction can round across a boundary. Raw record epochs
        # keep full-file and subset selection identical, including adjacent floats.
        while record > 0 and tdb_seconds < bounds(record)[0]:
            record -= 1
        while record + 1 < segment.record_count and tdb_seconds >= bounds(record)[1]:
            record += 1
        offset = (segment.first_address - 1 + record * segment.record_size) * 8
        words = struct.unpack_from(self.byte_order + str(segment.record_size) + "d", self.data, offset)
        if not all(math.isfinite(word) for word in words):
            raise InvalidSPKError("SPK record contains non-finite coefficients")
        x = (tdb_seconds - words[0]) / words[1]
        dimensions = 3 if segment.data_type == 2 else 6
        size = (segment.record_size - 2) // dimensions
        values, derivatives = [], []
        for component in range(dimensions):
            at = 2 + component * size
            value, derivative = _clenshaw(words[at:at + size], x)
            values.append(value)
            derivatives.append(derivative / words[1])
        velocity = derivatives if dimensions == 3 else values[3:]
        return StateVector(tuple(values[:3]), tuple(velocity))

    def state(self, target: int, center: int = 0, tdb_seconds: float = 0.0) -> StateVector:
        """Return the geometric target-minus-center state in J2000 axes."""
        if not math.isfinite(tdb_seconds):
            raise SPKCoverageError("TDB seconds must be finite")
        zero = StateVector((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        if target == center:
            return zero
        def active(target: int) -> SPKSegment | None:
            return next((item for item in reversed(self._segments_by_target.get(target, ()))
                         if item.start_seconds <= tdb_seconds <= item.end_seconds), None)
        target_path = {target: zero}
        body, accumulated = target, zero
        while (segment := active(body)) is not None:
            accumulated = accumulated + self._evaluate_segment(segment, tdb_seconds)
            body = segment.center
            if body in target_path:
                raise SPKPathError(f"cycle in SPK body chain at target {body}")
            target_path[body] = accumulated
            if body == center:
                return accumulated
        body, accumulated, visited = center, zero, set()
        while body not in target_path:
            if body in visited:
                raise SPKPathError(f"cycle in SPK body chain at target {body}")
            visited.add(body)
            segment = active(body)
            if segment is None:
                for endpoint in (target, center):
                    available = self._segments_by_target.get(endpoint, ())
                    if active(endpoint) is None and available:
                        lower = min(item.start_seconds for item in available)
                        upper = max(item.end_seconds for item in available)
                        from .coverage import date_label
                        raise SPKCoverageError(f"no coverage for target {endpoint} at {tdb_seconds}; "
                                               f"supported interval envelope {date_label(lower)} through {date_label(upper)}")
                raise SPKPathError(f"no SPK path from target {target} to center {center} at {tdb_seconds}")
            accumulated = accumulated + self._evaluate_segment(segment, tdb_seconds)
            body = segment.center
        return target_path[body] - accumulated
