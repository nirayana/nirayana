# SPDX-License-Identifier: MIT
"""Structural specification tests; synthetic polynomials are not astronomy keys."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
import math
from pathlib import Path
import struct

import pytest

from nirayana.spk import InvalidSPKError, SPK, SPKCoverageError, SPKPathError, UnsupportedSPKError


def synthetic_spk(segments=None, order="<"):
    """Build small DAF records directly from the published NAIF layout."""
    if segments is None:
        segments = [(301, 3, 2, [[1.0, 2.0, 3.0, 4.0], [0.0] * 4, [7.0, 0.0, 0.0, 0.0]])]
    arrays = []
    descriptors = []
    first = 385
    for target, center, kind, coefficients in segments:
        words = []
        for midpoint in (0.0, 20.0):
            words += [midpoint, 10.0] + [value for component in coefficients for value in component]
        size = 2 + sum(map(len, coefficients))
        words += [-10.0, 20.0, float(size), 2.0]
        end = first + len(words) - 1
        arrays.append(struct.pack(order + str(len(words)) + "d", *words))
        descriptors.append(struct.pack(order + "2d6i", -10.0, 30.0, target, center, 1, kind, first, end))
        first = end + 1
    data = bytearray(3072)
    data[:8] = b"DAF/SPK "
    struct.pack_into(order + "2i", data, 8, 2, 6)
    struct.pack_into(order + "3i", data, 76, 2, 2, first)
    data[88:96] = b"LTL-IEEE" if order == "<" else b"BIG-IEEE"
    data[699:727] = b"FTPSTR:\r:\n:\r\n:\r\x00:\x81:\x10\xce:ENDFTP"
    struct.pack_into(order + "3d", data, 1024, 0.0, 0.0, float(len(segments)))
    for index, descriptor in enumerate(descriptors):
        data[1048 + index * 40:1088 + index * 40] = descriptor
        data[2048 + index * 40:2088 + index * 40] = b"STRUCTURAL POLYNOMIAL".ljust(40)
    data += b"".join(arrays)
    data += bytes((-len(data)) % 1024)
    return data


@pytest.mark.parametrize("order", ["<", ">"])
def test_type2_polynomial_and_record_endpoints(order):
    kernel = SPK.from_bytes(synthetic_spk(order=order))
    for seconds in (-10.0, -7.5, 0.0, 9.0, 10.0, 20.0, 30.0):
        midpoint = 0.0 if seconds < 10.0 else 20.0
        x = (seconds - midpoint) / 10.0
        state = kernel.state(301, 3, seconds)
        assert state.position == pytest.approx((16.0 * x**3 + 6.0 * x**2 - 10.0 * x - 2.0, 0.0, 7.0), rel=1e-14, abs=1e-14)
        assert state.velocity == pytest.approx(((48.0 * x**2 + 12.0 * x - 10.0) / 10.0, 0.0, 0.0), rel=1e-14, abs=1e-14)
    assert kernel.state(301, 3, math.nextafter(10.0, -math.inf)).position[0] > 9.9
    assert kernel.state(301, 3, 10.0).position[0] == -2.0
    for seconds in (math.nextafter(-10.0, -math.inf), math.nextafter(30.0, math.inf), math.nan, math.inf):
        with pytest.raises(SPKCoverageError):
            kernel.state(301, 3, seconds)


def test_type3_uses_stored_velocity():
    coefficients = [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0], [11.0, 12.0], [13.0, 14.0], [15.0, 16.0]]
    for order in ("<", ">"):
        kernel = SPK.from_bytes(synthetic_spk([(1, 0, 3, coefficients)], order))
        for seconds, x in [(-10.0, -1.0), (0.0, 0.0), (30.0, 1.0)]:
            state = kernel.state(1, 0, seconds)
            assert state.position == tuple(a + b * x for a, b in coefficients[:3])
            assert state.velocity == tuple(a + b * x for a, b in coefficients[3:])


def constant(value):
    return [[value], [0.0], [0.0]]


def test_common_ancestor_and_latest_target_priority():
    segments = [(301, 3, 2, constant(2.0)), (399, 3, 2, constant(-1.0)),
                (3, 0, 2, constant(1e18))]
    kernel = SPK.from_bytes(synthetic_spk(segments))
    assert kernel.state(301, 399).position[0] == 3.0
    assert kernel.state(399, 301).position[0] == -3.0
    assert kernel.state(555, 555).position == (0.0, 0.0, 0.0)
    # Later segments mask older segments for a target even when centers differ.
    segments.append((301, 0, 2, constant(9.0)))
    kernel = SPK.from_bytes(synthetic_spk(segments))
    assert kernel.state(301, 0).position[0] == 9.0
    assert kernel.state(301, 3).position[0] == 9.0 - 1e18
    with pytest.raises(SPKPathError):
        kernel.state(999, 0)
    kernel = SPK.from_bytes(synthetic_spk([(1, 2, 2, constant(1.0)), (2, 1, 2, constant(1.0))]))
    with pytest.raises(SPKPathError):
        kernel.state(1, 0)


@pytest.mark.parametrize("offset,format_code,value", [
    (8, "i", 3), (76, "i", 99), (80, "i", 3), (84, "i", 999999),
    (1024, "d", 2.0), (1032, "d", 1.0), (1040, "d", 26.0),
    (1040, "d", math.nan), (1048, "d", 31.0), (1080, "i", -1),
    (1084, "i", 999999), (3072, "d", 1.0), (3080, "d", 0.0),
    (3320, "d", 3.5),
])
def test_rejects_malformed_metadata(offset, format_code, value):
    data = synthetic_spk()
    struct.pack_into("<" + format_code, data, offset, value)
    with pytest.raises(InvalidSPKError):
        SPK.from_bytes(data)


def test_rejects_truncated_unsupported_and_nonfinite_data():
    data = synthetic_spk()
    for length in (0, 8, 1024, 2048, len(data) - 1):
        with pytest.raises(InvalidSPKError):
            SPK.from_bytes(data[:length])
    for offset, replacement in [(0, b"BAD/SPK "), (699, b"X")]:
        damaged = data.copy()
        damaged[offset:offset + len(replacement)] = replacement
        with pytest.raises(InvalidSPKError):
            SPK.from_bytes(damaged)
    for offset, value in [(1072, 2), (1076, 20)]:
        damaged = data.copy()
        struct.pack_into("<i", damaged, offset, value)
        with pytest.raises(UnsupportedSPKError):
            SPK.from_bytes(damaged)
    damaged = data.copy()
    struct.pack_into("<d", damaged, 3088, math.inf)
    kernel = SPK.from_bytes(damaged)
    with pytest.raises(InvalidSPKError):
        kernel.state(301, 3)


def test_immutable_snapshot_and_concurrent_evaluation():
    original = synthetic_spk()
    kernel = SPK.from_bytes(original)
    original[:] = bytes(len(original))
    reference = kernel.state(301, 3)
    with pytest.raises(FrozenInstanceError):
        kernel.data = b""
    with pytest.raises(InvalidSPKError):
        kernel._initialize(bytes(original))
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(state == reference for state in pool.map(lambda _: kernel.state(301, 3), range(64)))
