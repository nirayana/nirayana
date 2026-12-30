# SPDX-License-Identifier: MIT
"""Audit mean sidereal longitude against public JPL rows and disclosed anchors."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from fetch_de440 import PINS, verify
from nirayana import Ayanamsa, ConstantDeltaT, Ephemeris, Instant, JulianDate, Sidereal

# Values disclosed in docs/AYANAMSA-ANCHORS.md: fitted, not historical definitions.
ANCHORS = {
    "lahiri": 23.8570923254552,
    "krishnamurti": 23.760240012072813,
    "raman": 22.41079101207282,
    "fagan_bradley": 24.740299966181283,
    "yukteshwar": 22.47880299955449,
}
EPOCH_YEARS = (1800, 1900, 1995, 2000, 2025, 2100, 2200)
BODIES = ("sun", "moon", "mercury", "venus", "mars", "jupiter",
          "saturn", "uranus", "neptune", "pluto")
VECTOR_FILES = ("positions-horizons.jsonl", "positions-horizons-full.jsonl")


def precession_arcsec(t: float) -> float:
    """P03 general precession p_A in arcseconds, TT centuries from J2000."""
    # Capitaine et al. 2005, A&A 432, Table 4 (milliarcseconds converted to arcseconds).
    # https://www.aanda.org/articles/aa/pdf/2005/10/aa1908.pdf#page=10
    return t * (5028.796195 + t * (1.1054348 + t * (0.00007964
                + t * (-0.000023857 - t * 0.0000000383))))


def wrapped_error_arcsec(actual: float, expected: float) -> float:
    if not math.isfinite(actual) or not math.isfinite(expected):
        raise ValueError("nonfinite longitude")
    return abs((actual - expected + 180.0) % 360.0 - 180.0) * 3600.0


def verify_rows(root: Path) -> list[dict]:
    folder = root / "tests" / "vectors"
    manifest = {item["name"]: item for item in json.loads(
        (folder / "manifest.json").read_text())["files"]}
    selected = {}
    for filename in VECTOR_FILES:
        raw = (folder / filename).read_bytes()
        item = manifest[filename]
        if hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError(f"{filename}: manifest hash mismatch")
        rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
        if len(rows) != item["rows"] or item["validation_set"] != "truth":
            raise ValueError(f"{filename}: manifest row or validation set mismatch")
        for row in rows:
            c = row["conventions"]
            if not (c["origin"] == "geocentric" and c["frame"] == "ecliptic"
                    and c["equinox"] == "mean_of_date" and c["precession_nutation"]):
                continue
            if row["fn"] != "position" or row["validation_set"] != "truth":
                raise ValueError("unexpected row kind")
            if row["source"]["ephemeris"] != "DE441; Nirayana uses DE440":
                raise ValueError("unexpected public ephemeris source")
            if c["delta_t_model"]["kind"] != "constant":
                raise ValueError("expected recorded constant TT-UT1")
            body = row["input"]["body"]
            match = [year for year in EPOCH_YEARS
                     if row["id"] == f"horizons-geocentric-{body}-{year}-ecliptic-mean_of_date-True"]
            if len(match) != 1 or (body, match[0]) in selected:
                raise ValueError(f"unexpected or duplicate row {row['id']}")
            selected[body, match[0]] = row
    expected = {(body, year) for body in BODIES for year in EPOCH_YEARS}
    if set(selected) != expected:
        raise ValueError("public mean-ecliptic coverage mismatch")
    return [selected[key] for key in sorted(expected)]


def audit(ephemeris: Ephemeris, rows: list[dict]) -> bool:
    if precession_arcsec(0.0) != 0.0:
        raise ValueError("J2000 propagation must be zero")
    if abs(wrapped_error_arcsec(359.99999, 0.00001) - 0.072) > 1e-6:
        raise ValueError("circular error self-check failed")
    position_max, anchor_max, wrapped, checks, failures = 0.0, 0.0, 0, 0, []
    anchor_results = {name: [0.0, 0.0, 0] for name in ANCHORS}
    for row in rows:
        c, inputs = row["conventions"], row["input"]
        ut = inputs["ut_jd"]
        delta = c["delta_t_model"]["seconds"]
        instant = Instant(JulianDate(**ut), ConstantDeltaT(delta))
        # Compute TT centuries separately from the recorded UT1 split and TT-UT1.
        centuries = ((ut["day_number"] - 2451545)
                     + (ut["hour"] - 12.0) / 24.0 + delta / 86400.0) / 36525.0
        options = {name: value for name, value in c.items()
                   if name not in {"delta_t_model", "absolute_tolerances"}}
        body = inputs["body"]
        tolerance = 0.05 if 1900 <= instant.ut.decimal_year() < 2101 else 0.5
        for name, anchor in ANCHORS.items():
            definition = Ayanamsa(name, anchor_mode="reference_j2000")
            expected_offset = (anchor + precession_arcsec(centuries) / 3600.0) % 360.0
            actual_offset = definition.degrees(instant)
            offset_error = wrapped_error_arcsec(actual_offset, expected_offset)
            raw = row["expect"]["longitude"] - expected_offset
            expected_position = raw % 360.0
            wrapped += int(not 0.0 <= raw < 360.0)
            longitude = ephemeris.position(
                body, instant, zodiac=Sidereal(definition), **options).longitude
            position_error = wrapped_error_arcsec(longitude, expected_position)
            checks += 1
            position_max = max(position_max, position_error)
            anchor_max = max(anchor_max, offset_error)
            stats = anchor_results[name]
            stats[0] = max(stats[0], offset_error)
            stats[1] = max(stats[1], position_error)
            stats[2] += 1
            if not 0.0 <= longitude < 360.0 or offset_error > 1e-6 or position_error > tolerance:
                failures.append(f"{row['id']} {name}: offset {offset_error:.9g} arcsec; "
                                f"position {position_error:.9g} arcsec (bound {tolerance})")
    if checks != len(EPOCH_YEARS) * len(BODIES) * len(ANCHORS) or wrapped == 0:
        raise ValueError("audit coverage or wrap case missing")
    print("Public DE441 Horizons mean-ecliptic directions vs Nirayana pinned DE440.")
    print("Named compatibility offsets are inputs, not independent anchor measurements.")
    print(f"{len(rows)} distinct body/epoch rows; {checks} sidereal comparisons; "
          f"{wrapped} expected wrap cases.")
    print("Anchor              checks  max offset error (arcsec)  max longitude error (arcsec)")
    for name, (offset, position, total) in anchor_results.items():
        print(f"{name:20s} {total:6d} {offset:25.9g} {position:28.9g}")
    print(f"Maximum offset error: {anchor_max:.9g} arcsec; "
          f"maximum longitude error: {position_max:.9g} arcsec.")
    print(f"Failures: {len(failures)}")
    for failure in failures:
        print(failure)
    return not failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True, type=Path,
                        help="local full, pinned JPL DE440 kernel")
    args = parser.parse_args()
    verify(args.kernel, *PINS["de440.bsp"])
    rows = verify_rows(ROOT)
    return int(not audit(Ephemeris(args.kernel), rows))


if __name__ == "__main__":
    raise SystemExit(main())
