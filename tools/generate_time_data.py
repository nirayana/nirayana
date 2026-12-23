# SPDX-License-Identifier: MIT
"""Generate immutable time tables from attributed publication data."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from nirayana.calendar import CalendarDate  # noqa: E402


def main() -> None:
    spline = []
    for line in (ROOT / "docs/data/deltat-spline-2020.txt").read_text().splitlines():
        fields = line.split()
        if len(fields) == 7 and re.fullmatch(r"\d+", fields[0]):
            spline.append(tuple(float(value) for value in fields[1:]))
    observed = []
    for line in (ROOT / "docs/data/deltat-observed.txt").read_text().splitlines():
        year, month, day, value = line.split()
        epoch = CalendarDate(int(year), int(month), int(day)).to_julian_date()
        observed.append((epoch.day_number, float(value)))
    if len(spline) != 58 or len(observed) != 639:
        raise ValueError("input snapshot does not match the documented table counts")
    attribution = "Generated from the attributed primary data in docs/NOTICE-TIME.md."
    python = ["# SPDX-License-Identifier: MIT", f'"""{attribution}"""', "", "SPLINE = ("]
    python.extend("    " + repr(row) + "," for row in spline)
    python.extend([")", "", "OBSERVED = ("])
    python.extend("    " + repr(row) + "," for row in observed)
    python.extend([")", ""])
    (ROOT / "python/nirayana/_deltat_data.py").write_text("\n".join(python))
    swift = ["// SPDX-License-Identifier: MIT", "// " + attribution,
             "enum DeltaTData {", "    static let spline: [[Double]] = ["]
    swift.extend("        [" + ", ".join(repr(value) for value in row) + "]," for row in spline)
    swift.extend(["    ]", "    static let observed: [(Int, Double)] = ["])
    swift.extend(f"        ({day}, {repr(value)})," for day, value in observed)
    swift.extend(["    ]", "}", ""])
    (ROOT / "Sources/Nirayana/DeltaTData.swift").write_text("\n".join(swift))
    typescript = ["// SPDX-License-Identifier: MIT", "// " + attribution, "",
                  "/** Start year, end year and four cubic coefficients. */",
                  "export const SPLINE: ReadonlyArray<readonly [number, number, number, number, number, number]> = ["]
    typescript.extend("  [" + ", ".join(repr(value) for value in row) + "]," for row in spline)
    typescript.extend(["];", "", "/** Julian day number at 0h and observed TT minus UT1 in seconds. */",
                       "export const OBSERVED: ReadonlyArray<readonly [number, number]> = ["])
    typescript.extend(f"  [{day}, {repr(value)}]," for day, value in observed)
    typescript.extend(["];", ""])
    (ROOT / "typescript/src/deltaTData.ts").write_text("\n".join(typescript))


if __name__ == "__main__":
    main()
