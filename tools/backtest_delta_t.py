# SPDX-License-Identifier: MIT
"""Backtest the future delta T rules: apply each at past dates and compare with later table values.

Uses only this repository's spline and observed data. The published parabola was itself
fitted to that history, so this ranks extrapolation rules; it is not an accuracy claim.
Before 1973 the table is a smoothed spline, so its rate already reflects later years.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from nirayana import CalendarDate, DefaultDeltaT  # noqa: E402
from nirayana.time import _parabola, _parabola_rate, _remaining_gap  # noqa: E402

LAST_YEAR = 2026.0


def main() -> None:
    model, cache = DefaultDeltaT(), {}

    def table(year: float) -> float:
        if year not in cache:
            start, end = (CalendarDate(int(year) + n, 1, 1).to_julian_date() for n in (0, 1))
            elapsed = (year - int(year)) * (end.day_number - start.day_number)
            cache[year] = model.seconds(start.adding_seconds(elapsed * 86400.0))
        return cache[year]

    print("| First start | Years ahead | Start dates | `match_endpoint` (s) | `match_value_and_rate` (s) |")
    print("| ---: | ---: | ---: | ---: | ---: |")
    for first in (1721.0, 1851.0, 1974.5):
        for lead in (1, 5, 10, 25, 50, 100):
            origins = [first + step / 2 for step in range(int((LAST_YEAR - lead - first) * 2) + 1)]
            if len(origins) < 20:
                continue
            old = new = 0.0
            for origin in origins:
                gap = table(origin) - _parabola(origin)
                gap_rate = table(origin) - table(origin - 1.0) - _parabola_rate(origin)
                expected = table(origin + lead) - _parabola(origin + lead)
                old += abs(gap - expected)
                new += abs(_remaining_gap(gap, gap_rate, lead) - expected)
            print(f"| {first:.1f} | {lead} | {len(origins)} | {old / len(origins):.2f} | {new / len(origins):.2f} |")


if __name__ == "__main__":
    main()
