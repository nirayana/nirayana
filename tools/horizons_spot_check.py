# SPDX-License-Identifier: MIT
"""Replay a recorded official JPL Horizons geometric state query."""
import argparse
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from nirayana.spk import SPK


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel", type=Path)
    parser.add_argument("--reference", type=Path,
                        default=Path(__file__).resolve().parents[1] / "tests/references/horizons-moon.json")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    source = json.loads(args.reference.read_text())
    result = source["response"]["result"]
    if "{source: DE441}" not in result or "Output type     : GEOMETRIC" not in result:
        raise ValueError("recorded query identity or correction convention differs")
    kernel = SPK(args.kernel)
    rows = []
    for line in result.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines():
        fields = [field.strip() for field in line.split(",")]
        jd = float(fields[0])
        reference = list(map(float, fields[2:8]))
        actual = kernel.state(301, 399, (jd - 2451545.0) * 86400.0)
        position_error = math.sqrt(sum((a - b)**2 for a, b in zip(actual.position, reference[:3])))
        velocity_error = math.sqrt(sum((a - b)**2 for a, b in zip(actual.velocity, reference[3:])))
        a, b = actual.position, reference[:3]
        cross = (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
        angle = math.atan2(math.sqrt(sum(x*x for x in cross)), sum(x*y for x,y in zip(a,b)))
        rows.append(f"| {jd} | {position_error*1000:.9g} | {velocity_error:.9g} | {math.degrees(angle)*3600:.9g} |")
    report = "\n".join([
        "# JPL Horizons geometric Moon spot checks", "",
        "Recorded GET query and complete response: `tests/references/horizons-moon.json`.",
        "TDB epochs; Moon minus Earth; ICRF axes; geometric vectors; km and km/s.",
        "Horizons reports **DE441** while this project evaluates **DE440**. These",
        "are diagnostic differences between solutions, not a strict DE440 oracle.", "",
        "| TDB JD | Position norm difference (m) | Velocity norm difference (km/s) | Direction difference (arcsec) |",
        "| --- | ---: | ---: | ---: |", *rows, "",
        "No apparent-position tolerance is claimed by this geometric M1 check.", "",
    ])
    print(report)
    if args.report:
        args.report.write_text(report)


if __name__ == "__main__":
    main()
