# SPDX-License-Identifier: MIT
"""Compare language operation order and measure raw Swift SPK throughput."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from nirayana.spk import SPK
from nirayana import CalendarDate, Instant


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", type=Path)
    parser.add_argument("kernel", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    data = subprocess.check_output([str(args.probe), str(args.kernel)], text=True)
    kernel = SPK(args.kernel)
    errors = []
    count = 0
    for line in data.splitlines():
        row = json.loads(line)
        state = kernel.state(row["target"], center=row["center"],
                             tdb_seconds=row["tdb_seconds"])
        for actual, expected in zip(state.position + state.velocity,
                                    row["position"] + row["velocity"]):
            assert math.isfinite(actual) and math.isfinite(expected)
            error = abs(actual - expected) / max(abs(actual), abs(expected), 1e-300)
            errors.append(error)
        count += 1
    failures = sum(error > 1e-12 for error in errors)
    errors.sort()
    time_data = subprocess.check_output([str(args.probe), str(args.kernel), "--time"], text=True)
    time_errors = []
    calendar_failures = 0
    time_count = 0
    for line in time_data.splitlines():
        row = json.loads(line)
        date = CalendarDate(row["year"], row["month"], 1, row["hour"], row["calendar"])
        ut = date.to_julian_date()
        instant = Instant(ut)
        calendar_failures += int(not (ut.day_number == row["day_number"]
            and ut.day_of_week == row["weekday"] and row["round_trip_exact"]
            and ut.to_calendar(date.calendar) == date))
        calendar_failures += int(instant.tt.day_number != row["tt_day"]
                                 or instant.tdb.day_number != row["tdb_day"])
        for actual, expected in ((instant.delta_t_seconds, row["delta_t_seconds"]),
                                  (instant.tdb_minus_tt_seconds, row["tdb_minus_tt_seconds"]),
                                  (instant.tt.hour, row["tt_hour"]),
                                  (instant.tdb.hour, row["tdb_hour"])):
            assert math.isfinite(actual) and math.isfinite(expected)
            time_errors.append(abs(actual - expected) / max(abs(actual), abs(expected), 1e-300))
        time_count += 1
    time_errors.sort()
    time_failures = sum(error > 1e-12 for error in time_errors)
    bench = json.loads(subprocess.check_output(
        [str(args.probe), str(args.kernel), "--benchmark"], text=True))
    report = (
        "# M1 cross-language and throughput validation\n\n"
        "| Function | States | Components | Maximum relative error | P99 | Failures |\n"
        "| --- | ---: | ---: | ---: | ---: | ---: |\n"
        f"| SPK Swift/Python | {count} | {len(errors)} | {max(errors):.17g} | "
        f"{errors[math.ceil(len(errors) * 0.99) - 1]:.17g} | {failures} |\n\n"
        "| Function | Dates | Compared fields | Maximum relative error | P99 | Failures |\n"
        "| --- | ---: | ---: | ---: | ---: | ---: |\n"
        f"| Calendar exact round trip and language parity | {time_count} | day, hour, weekday | 0 | 0 | {calendar_failures} |\n"
        f"| Delta T and ERFA time parity | {time_count} | {len(time_errors)} | {max(time_errors):.17g} | "
        f"{time_errors[math.ceil(len(time_errors)*0.99)-1]:.17g} | {time_failures} |\n\n"
        f"Swift optimized geocentric lunar **geometric SPK states**: "
        f"{bench['states_per_second']:,.0f}/s; {bench['count']:,} calls in "
        f"{bench['seconds']:.6f} s; checksum {bench['checksum']:.17g}.\n\n"
        "This measures M1 raw-state evaluation, not the M2 apparent-position "
        "pipeline. The 100,000 apparent positions/s requirement remains unmeasured.\n"
    )
    print(report)
    if args.report:
        args.report.write_text(report)
    if failures or time_failures or calendar_failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
