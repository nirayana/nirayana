# SPDX-License-Identifier: MIT
"""Extract independently recorded state components from official JPL testpo.440."""

from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from types import MappingProxyType

SOURCE_URL = "https://ssd.jpl.nasa.gov/ftp/eph/planets/ascii/de440/testpo.440"
SOURCE_SHA256 = "45084a7f406b8e41032e7d99dd8042d4df97a9f752a68c06d1a27af16693429f"
GUIDE_URL = "https://ssd.jpl.nasa.gov/ftp/eph/planets/fortran/userguide.txt"
BODY_IDS = MappingProxyType({1: 1, 2: 2, 3: 399, 4: 4, 5: 5, 6: 6, 7: 7,
                             8: 8, 9: 9, 10: 301, 11: 10, 12: 0, 13: 3})
ASTRONOMICAL_UNIT_KM = 149597870.7


def extract(source: Path, start_jd: float = 2287184.5,
            end_jd: float = 2688976.5) -> tuple[list[dict], dict[str, int]]:
    """Retain original lines for position/velocity object records."""
    if start_jd > end_jd:
        raise ValueError("start Julian day must not be after end Julian day")
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SOURCE_SHA256:
        raise ValueError("testpo.440 SHA-256 does not match the first official JPL download")
    active = False
    rows = []
    counts: Counter = Counter()
    for number, line in enumerate(data.decode("ascii").splitlines(), 1):
        if not active:
            if line.strip() == "EOT":
                active = True
            continue
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 7 or fields[0] != "440":
            raise ValueError(f"unexpected testpo record at line {number}")
        _, _, jd_text, target_text, center_text, component_text, value_text = fields
        jd = float(jd_text)
        target, center, component = int(target_text), int(center_text), int(component_text)
        counts["total"] += 1
        if target not in BODY_IDS or center not in BODY_IDS:
            counts["unavailable_orientation_or_time"] += 1
            continue
        if not 1 <= component <= 6:
            raise ValueError(f"unexpected state component {component} at line {number}")
        if not start_jd <= jd <= end_jd:
            counts["outside_requested_range"] += 1
            continue
        rounding = float(Decimal(5).scaleb(Decimal(value_text).as_tuple().exponent - 1))
        rows.append({
            "id": f"testpo-440-L{number}", "fn": "spk",
            "input": {"target": BODY_IDS[target], "center": BODY_IDS[center],
                      "tdb_seconds": (jd - 2451545.0) * 86400.0},
            "expect": {"component": component, "value": float(value_text)},
            "conventions": {"frame": "J2000", "time_scale": "TDB", "ephemeris": "DE440",
                            "units": "au" if component <= 3 else "au/day",
                            "astronomical_unit_km": ASTRONOMICAL_UNIT_KM,
                            "tolerance": 1e-13, "tolerance_source": GUIDE_URL,
                            "printed_rounding": rounding},
            "source": {"url": SOURCE_URL, "sha256": digest, "line_number": number, "line": line},
        })
        counts["included"] += 1
    if not active or not rows:
        raise ValueError("testpo file has no usable state records in the requested date range")
    return rows, dict(counts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--start-jd", type=float, default=2287184.5)
    parser.add_argument("--end-jd", type=float, default=2688976.5)
    args = parser.parse_args()
    try:
        rows, counts = extract(args.source, args.start_jd, args.end_jd)
        text = "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows)
        repository = Path(__file__).resolve().parents[1]
        if repository in args.destination.resolve().parents and len(text.encode()) > 5000000:
            raise ValueError("full-range vector file exceeds repository size limit; write it to an external cache")
        args.destination.parent.mkdir(parents=True, exist_ok=True)
        args.destination.write_text(text, encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
