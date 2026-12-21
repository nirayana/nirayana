# SPDX-License-Identifier: MIT
"""Reproduce the historical source-edition audit using published decimal data."""
from decimal import Decimal
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def coefficients(path):
    rows = []
    for line in path.read_text().splitlines():
        fields = line.split()
        if len(fields) == 7 and fields[0].isdigit():
            rows.append(tuple(Decimal(value) for value in fields[1:]))
    return rows


def published_value(rows, year):
    year = Decimal(year)
    start, end, *terms = next(row for row in rows if row[0] <= year < row[1])
    fraction = (year - start) / (end - start)
    return sum(term * fraction ** power for power, term in enumerate(terms) if power) + terms[0]


def main():
    from nirayana import CalendarDate, DefaultDeltaT
    original = coefficients(ROOT / "docs/data/deltat-spline-2016.txt")
    revised = coefficients(ROOT / "docs/data/deltat-spline-2020.txt")
    print("| Year | 2016 S15 (s) | 2020 S15 (s) | Nirayana (s) |")
    print("| ---: | ---: | ---: | ---: |")
    model = DefaultDeltaT()
    for year in (-720, 0, 500, 1000, 1150, 1500, 1600, 1650, 1700, 1750, 1850):
        actual = model.seconds(CalendarDate(year, 1, 1).to_julian_date())
        print(f"| {year} | {published_value(original, year):.6f} | {published_value(revised, year):.6f} | {actual:.6f} |")
    errors = []
    for year in range(-720, 1750):
        for month in (1, 4, 7, 10):
            date = CalendarDate(year, month, 1).to_julian_date()
            # Decimal evaluation is independent of the runtime Horner arithmetic.
            expected = published_value(revised, Decimal.from_float(date.decimal_year()))
            errors.append(abs(Decimal.from_float(model.seconds(date)) - expected))
    print(f"\n{len(errors)} historical samples; maximum absolute decimal residual: {max(errors):.9E} s")


if __name__ == "__main__":
    main()
