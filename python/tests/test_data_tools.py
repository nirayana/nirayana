# SPDX-License-Identifier: MIT
"""JPL reference validation, byte preservation, and download integrity checks."""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
from pathlib import Path
import random
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import extract_testpo
import fetch_de440
from subset_spk import DEFAULT_TARGETS, build_subset, read_segments, subset
from validate_vectors import Measurement, evaluate_spk, load_vectors, markdown_report
from nirayana.spk import SPK, SPKCoverageError

FIXTURE = ROOT / "tests/data/de440-test.bsp"
VECTOR_FILE = ROOT / "tests/vectors/spk-testpo.jsonl"


def _state_bytes(state: object) -> bytes:
    return struct.pack("<6d", *(state.position + state.velocity))


def _compare(first: SPK, second: SPK, samples: int = 40) -> int:
    """Compare binary64 bit patterns, including boundaries and signed zero."""
    generator = random.Random(440)
    comparisons = 0
    for segment in second.segments:
        times = [segment.start_seconds, segment.end_seconds]
        times.extend(generator.uniform(segment.start_seconds, segment.end_seconds) for _ in range(samples))
        for index in range(segment.record_count):
            boundary = segment.initial_epoch + index * segment.interval_length
            for time in (math.nextafter(boundary, -math.inf), boundary, math.nextafter(boundary, math.inf)):
                if segment.start_seconds <= time <= segment.end_seconds:
                    times.append(time)
        for time in times:
            assert _state_bytes(first.state(segment.target, segment.center, time)) == _state_bytes(second.state(segment.target, segment.center, time))
            comparisons += 1
    return comparisons


def _synthetic(kind: int, order: str, segments: int = 1) -> bytes:
    """Make structural records for full/subset invariants, not scientific keys."""
    groups = (segments + 24) // 25
    metadata_count = 1 + 2 * groups
    header = bytearray(1024)
    header[:8] = b"DAF/SPK "
    struct.pack_into(order + "ii", header, 8, 2, 6)
    header[16:76] = b"Structural subset test".ljust(60, b" ")
    header[88:96] = b"LTL-IEEE" if order == "<" else b"BIG-IEEE"
    dimensions = 3 if kind == 2 else 6
    size = 2 + 3 * dimensions
    payloads = []
    descriptors = []
    first = metadata_count * 128 + 1
    for index in range(segments):
        values = []
        for record in range(3):
            values.extend([10.0 + record * 20.0, 10.0])
            for component in range(dimensions):
                values.extend([index + component + 0.5, record - 0.75, 0.125])
        values.extend([0.0, 20.0, float(size), 3.0])
        payload = struct.pack(order + str(len(values)) + "d", *values)
        last = first + len(values) - 1
        descriptors.append((0.0, 60.0, 1000 + index, 0, 1, kind, first, last))
        payloads.append(payload)
        first = last + 1
    struct.pack_into(order + "iii", header, 76, 2, 2 + 2 * (groups - 1), first)
    result = bytearray(header)
    for group in range(groups):
        summaries, names = bytearray(1024), bytearray(b" " * 1024)
        entries = descriptors[group * 25:(group + 1) * 25]
        following = 2 + (group + 1) * 2 if group + 1 < groups else 0
        preceding = 2 + (group - 1) * 2 if group else 0
        struct.pack_into(order + "ddd", summaries, 0, float(following), float(preceding), float(len(entries)))
        for index, descriptor in enumerate(entries):
            struct.pack_into(order + "ddiiiiii", summaries, 24 + 40 * index, *descriptor)
            names[index * 40:(index + 1) * 40] = f"structural target {descriptor[2]}".encode().ljust(40, b" ")
        result.extend(summaries)
        result.extend(names)
    for payload in payloads:
        result.extend(payload)
    result.extend(bytes(-len(result) % 1024))
    return bytes(result)


@pytest.mark.parametrize("kind", [2, 3])
@pytest.mark.parametrize("order", ["<", ">"])
def test_subset_types_byte_orders_and_multiple_summary_records(kind: int, order: str) -> None:
    original = _synthetic(kind, order, segments=27)
    selected = build_subset(original, 20.0, 40.0, tuple(range(1000, 1027)))
    original_reader, selected_reader = SPK.from_bytes(original), SPK.from_bytes(selected)
    assert len(selected_reader.segments) == 27
    assert selected_reader.byte_order == order
    assert all(segment.record_count == 2 for segment in selected_reader.segments)
    assert _compare(original_reader, selected_reader) > 1000


def test_fixture_subset_preserves_raw_coefficients_and_state_bits(tmp_path: Path) -> None:
    destination = tmp_path / "smaller.bsp"
    manifest = subset(FIXTURE, destination, 2451545.0, 2452275.0)
    original, selected = SPK(FIXTURE), SPK(destination)
    assert manifest["bytes"] < FIXTURE.stat().st_size
    assert set(manifest["targets"]) == set(DEFAULT_TARGETS)
    for segment in selected.segments:
        full_segment = next(item for item in original.segments if item.target == segment.target)
        record_offset = round((segment.initial_epoch - full_segment.initial_epoch) / segment.interval_length)
        start = (full_segment.first_address - 1 + record_offset * full_segment.record_size) * 8
        length = segment.record_size * segment.record_count * 8
        subset_start = (segment.first_address - 1) * 8
        assert original.data[start:start + length] == selected.data[subset_start:subset_start + length]
    assert _compare(original, selected) > 1000
    with pytest.raises(SPKCoverageError):
        selected.state(301, 399, -1.0)


@pytest.mark.parametrize("start,end,targets", [
    (10.0, 0.0, (1000,)), (math.nan, 20.0, (1000,)),
    (0.0, math.inf, (1000,)), (0.0, 20.0, ()),
    (-1.0, 20.0, (1000,)), (0.0, 61.0, (1000,)), (0.0, 20.0, (9999,)),
])
def test_subset_rejects_invalid_or_uncovered_requests(start: float, end: float, targets: tuple[int, ...]) -> None:
    with pytest.raises(ValueError):
        build_subset(_synthetic(2, "<"), start, end, targets)


def test_subset_rejects_unsupported_type_and_bad_directory() -> None:
    original = _synthetic(2, "<")
    bad_kind = bytearray(original)
    struct.pack_into("<i", bad_kind, 1024 + 24 + 28, 9)
    with pytest.raises(ValueError, match="unsupported"):
        build_subset(bytes(bad_kind), 0.0, 20.0, (1000,))
    bad_directory = bytearray(original)
    segment = read_segments(original)[1][0]
    struct.pack_into("<d", bad_directory, (segment.last - 1) * 8, 1000.0)
    with pytest.raises(ValueError, match="directory"):
        build_subset(bytes(bad_directory), 0.0, 20.0, (1000,))


@pytest.mark.parametrize("corruption", ["summary_cycle", "metadata_overlap", "midpoint", "transfer_marker"])
def test_subset_rejects_malformed_binary_layout(corruption: str) -> None:
    source = bytearray(_synthetic(2, "<"))
    segment = read_segments(source)[1][0]
    if corruption == "summary_cycle":
        struct.pack_into("<d", source, 1024, 2.0)
    elif corruption == "metadata_overlap":
        struct.pack_into("<i", source, 1024 + 24 + 32, 129)
    elif corruption == "midpoint":
        struct.pack_into("<d", source, (segment.first - 1) * 8, math.nan)
    else:
        source[699] = 1
    with pytest.raises(ValueError):
        build_subset(bytes(source), 0.0, 20.0, (1000,))


def test_subset_size_failure_is_atomic(tmp_path: Path) -> None:
    output = tmp_path / "small.bsp"
    output.write_bytes(b"existing output")
    with pytest.raises(ValueError, match="exceeding"):
        subset(FIXTURE, output, 2451545.0, 2452275.0, max_bytes=1)
    assert output.read_bytes() == b"existing output"
    assert list(tmp_path.iterdir()) == [output]


class _Response(io.BytesIO):
    def __init__(self, data: bytes, length: int | None):
        super().__init__(data)
        self.headers = {} if length is None else {"Content-Length": str(length)}


def test_fetch_download_cache_reuse_and_hash_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    content = b"structural kernel bytes"
    digest = hashlib.sha256(content).hexdigest()
    monkeypatch.setattr(fetch_de440, "PINS", {"de440.bsp": (len(content), digest)})
    monkeypatch.setattr(fetch_de440.urllib.request, "urlopen", lambda *args, **kwargs: _Response(content, len(content)))
    path = fetch_de440.fetch(cache=tmp_path)
    assert path.read_bytes() == content
    monkeypatch.setattr(fetch_de440.urllib.request, "urlopen", lambda *args, **kwargs: pytest.fail("verified cache must not use network"))
    assert fetch_de440.fetch(cache=tmp_path) == path
    path.write_bytes(b"x" * len(content))
    with pytest.raises(fetch_de440.IntegrityError, match="SHA-256"):
        fetch_de440.fetch(cache=tmp_path)


@pytest.mark.parametrize("content,announced", [(b"short", 20), (b"short", None), (b"x" * 50, None)])
def test_fetch_failure_leaves_no_partial_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                             content: bytes, announced: int | None) -> None:
    monkeypatch.setattr(fetch_de440, "PINS", {"de440.bsp": (10, "0" * 64)})
    monkeypatch.setattr(fetch_de440.urllib.request, "urlopen", lambda *args, **kwargs: _Response(content, announced))
    with pytest.raises(fetch_de440.IntegrityError):
        fetch_de440.fetch(cache=tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_default_cache_ignores_a_relative_location(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert fetch_de440.default_cache() == tmp_path / "nirayana"
    for ignored in ("", "cache", "./cache", "../x", "~/cache"):
        monkeypatch.setenv("XDG_CACHE_HOME", ignored)
        assert fetch_de440.default_cache() == Path.home() / ".cache" / "nirayana"
    monkeypatch.delenv("XDG_CACHE_HOME")
    assert fetch_de440.default_cache() == Path.home() / ".cache" / "nirayana"


def test_fetch_refuses_repository_cache() -> None:
    with pytest.raises(ValueError, match="outside"):
        fetch_de440.fetch(cache=ROOT / "forbidden-cache")


def test_shared_testpo_vectors() -> None:
    kernel = SPK(FIXTURE)
    rows = load_vectors([VECTOR_FILE])
    assert len(rows) == 412
    for row in rows:
        assert row["source"]["sha256"] == extract_testpo.SOURCE_SHA256
        fields = row["source"]["line"].split()
        assert row["expect"]["value"] == float(fields[-1])
        assert row["input"]["target"] == extract_testpo.BODY_IDS[int(fields[3])]
        assert row["input"]["center"] == extract_testpo.BODY_IDS[int(fields[4])]
        measurement = evaluate_spk(kernel, row)
        assert measurement.error <= measurement.tolerance, measurement.identifier


def test_extraction_keeps_original_numeric_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    originals = load_vectors([VECTOR_FILE])[:2]
    text = "Structural extraction fixture\nEOT\n" + "\n".join(row["source"]["line"] for row in originals) + "\n"
    source = tmp_path / "testpo.440"
    source.write_text(text)
    monkeypatch.setattr(extract_testpo, "SOURCE_SHA256", hashlib.sha256(text.encode()).hexdigest())
    extracted, counts = extract_testpo.extract(source)
    assert counts == {"total": 2, "included": 2}
    for original, actual in zip(originals, extracted):
        assert actual["source"]["line"] == original["source"]["line"]
        assert actual["expect"] == original["expect"]
        assert actual["input"] == original["input"]
    source.write_text(text + "changed")
    with pytest.raises(ValueError, match="SHA-256"):
        extract_testpo.extract(source)


def test_report_nearest_rank_and_failure_count() -> None:
    data = [Measurement("sample", "unit", str(index), float(index), 98.0) for index in range(100)]
    report = markdown_report(data)
    assert "| sample | unit | 100 | 99 | 98 | 1 |" in report
    assert "`99`" in report


@pytest.mark.skipif(not os.environ.get("NIRAYANA_DE440"), reason="full DE440 was not configured")
def test_full_kernel_subset_is_bit_identical() -> None:
    full = SPK(os.environ["NIRAYANA_DE440"])
    assert _compare(full, SPK(FIXTURE), samples=100) > 10000


@pytest.mark.skipif(not (os.environ.get("NIRAYANA_DE440") and os.environ.get("NIRAYANA_FULL_VECTORS")),
                    reason="full DE440 and full vectors were not configured")
def test_full_range_testpo() -> None:
    full = SPK(os.environ["NIRAYANA_DE440"])
    rows = load_vectors([Path(os.environ["NIRAYANA_FULL_VECTORS"])])
    assert len(rows) == 11354
    for row in rows:
        measurement = evaluate_spk(full, row)
        assert measurement.error <= measurement.tolerance, measurement.identifier
