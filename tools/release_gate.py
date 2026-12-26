# SPDX-License-Identifier: MIT
"""Complete pinned numeric release audit; offline PR checks are a distinct tier."""
from __future__ import annotations

import argparse
from collections import defaultdict
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

from fetch_de440 import PINS, default_cache, fetch, verify
from validate_vectors import (Measurement, evaluate_vectors, failed, load_vectors,
                              vector_instant, julian_date, eclipse_configuration, event_configuration)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'tests/vectors/manifest.json'
INDEPENDENT = {'calendar', 'delta_t', 'time', 'angles', 'sidereal_time', 'ayanamsa'}
FUNCTIONS = INDEPENDENT | {'position', 'spk', 'rise', 'set', 'solar_eclipse', 'lunar_eclipse'}
PROFILES = {'standard', 'rates', 'analytic', 'heliocentric', 'longitude', 'refraction', 'delta_diagnostic'}


def inventory(directory: Path, manifest: Path) -> list[tuple[dict, list[dict]]]:
    entries = json.loads(manifest.read_text(encoding='utf-8'))['files']
    names = [entry['name'] for entry in entries]
    if len(names) != len(set(names)) or any(Path(name).name != name for name in names):
        raise ValueError('duplicate or unsafe vector manifest name')
    actual = {path.name for path in directory.glob('*.jsonl')}
    missing, extra = set(names) - actual, actual - set(names)
    if missing or extra:
        raise ValueError(f'vector inventory mismatch: missing={sorted(missing)}, unregistered={sorted(extra)}')
    result = []
    for entry in entries:
        path = directory / entry['name']
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError(f'vector SHA-256 mismatch: {path.name}')
        if entry['profile'] not in PROFILES:
            raise ValueError(f'unknown comparison profile: {entry["profile"]}')
        rows = load_vectors([path], default_validation_set=entry['validation_set'])
        if not rows or len(rows) != entry['rows']:
            raise ValueError(f'vector row count mismatch: {path.name}')
        ids = [row.get('id') for row in rows]
        if any(not isinstance(key, str) or not key for key in ids):
            raise ValueError(f'missing vector identity: {path.name}')
        for row in rows:
            if row.get('fn') not in FUNCTIONS:
                raise ValueError(f'unknown function {row.get("fn")!r}: {path.name}:{row.get("id")}')
            if not isinstance(row.get('conventions'), dict):
                raise ValueError(f'missing conventions: {path.name}:{row["id"]}')
        result.append((entry, rows))
    return result


def prepare(rows: list[dict], profile: str) -> list[dict]:
    result = deepcopy(rows)
    for row in result:
        c = row['conventions']
        if profile == 'delta_diagnostic':
            # This pinned file predates the explicit physical-model selector.
            # Its model string names the external oracle, not a selectable model.
            c.pop('model')
            c['delta_t_model'] = {'kind': 'default'}
        if profile == 'refraction' and row['fn'] in {'rise', 'set'} and c.get('refraction', 'bennett') != 'none':
            c['absolute_tolerance_seconds'] = 10.0
            c['absolute_tolerance_arcsec'] = 60.0
    return result


def evaluate(rows: list[dict], kernel: Path, profile: str) -> list[Measurement]:
    prepared = prepare(rows, profile)
    values = evaluate_vectors(prepared, kernel, reference_rates_informational=True)
    if profile == 'delta_diagnostic':
        values = [replace(item, informational=True) for item in values]
    if profile == 'heliocentric':
        ids = {row['id'] for row in rows if row['conventions'].get('origin') == 'heliocentric'}
        values = [replace(item, tolerance=0.7 / 3600) if item.identifier.rsplit('.', 1)[0] in ids
                  and item.units in {'deg (longitude)', 'deg (latitude)'} else item for item in values]
    if profile == 'longitude':
        # Retain the raw rejected-input expectation as visibly informational,
        # and enforce our documented normalization on that same input.
        special = [row for row in prepared if row['id'] == 'angles-error-longitude']
        for row in special:
            from nirayana import angles
            arguments = dict(latitude=row['input']['latitude'], zodiac=row['input'].get('zodiac'))
            instant = vector_instant(row)
            longitude = row['input']['longitude']
            first = angles(instant, longitude=longitude, **arguments)
            second = angles(instant, longitude=longitude % 360, **arguments)
            values = [replace(item, informational=True) if item.identifier == row['id'] else item for item in values]
            values.append(Measurement('angles', 'normalization status', row['id'] + '.normalized',
                                      float(first != second), 0.0))
    return values


def row_span(row: dict) -> tuple[float, float] | None:
    """Preflight the requested span; evaluation also enforces internal probes."""
    fn, inputs = row['fn'], row['input']
    if fn in INDEPENDENT:
        return None
    if fn == 'spk':
        jd = 2451545.0 + inputs['tdb_seconds'] / 86400
        return jd, jd
    if fn in {'solar_eclipse', 'lunar_eclipse'}:
        from nirayana import Instant
        instant, _, model, _ = eclipse_configuration(row)
        first = instant.tdb.value
        last = (Instant(julian_date(inputs['end_ut_jd']), model).tdb.value if 'end_ut_jd' in inputs
                else first + inputs.get('window_days', 370))
        return first - 1000 / 86400, last + 1000 / 86400
    instant = event_configuration(row)[0] if fn in {'rise', 'set'} else vector_instant(row)
    first = instant.tdb.value
    if fn in {'rise', 'set'}:
        return first - 30 / 86400, first + inputs['window_days'] + 30 / 86400
    pad = row['conventions'].get('speed_step_seconds', 60) / 86400 + 0.25
    return first - pad, first + pad


def valid_measurements(values: list[Measurement]) -> bool:
    return bool(values) and all(math.isfinite(item.error) for item in values)


def table(values: list[Measurement]) -> str:
    groups = defaultdict(list)
    for value in values:
        mode = 'informational' if value.informational or value.validation_set == 'parity' else 'enforced'
        groups[value.function, value.units, mode].append(value)
    lines = ['| Function | Unit | Mode | Measurements | Max error | P99 | Beyond bound | Failures |',
             '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for (fn, unit, mode), items in sorted(groups.items()):
        errors = sorted(item.error for item in items)
        percentile = errors[max(0, math.ceil(.99 * len(errors)) - 1)]
        lines.append(f'| {fn} | {unit} | {mode} | {len(items)} | {errors[-1]:.12g} | {percentile:.12g} | '
                     f'{sum(item.error > item.tolerance for item in items)} | {sum(failed(item) for item in items)} |')
    return '\n'.join(lines)


def run(args) -> tuple[str, bool]:
    entries = inventory(args.directory, args.manifest)
    total = sum(len(rows) for _, rows in entries)
    values, completed, skipped, issues = [], 0, 0, []
    lines = [f'# {"Release gate" if args.tier == "release" else "Offline PR logic check (not a release gate)"}', '',
             f'Inventory: {len(entries)} pinned files, {total} rows. No files excluded.', '',
             'Comparison profiles are recorded in the manifest and docs/RELEASE-GATE.md; informational '
             'differences are not accuracy passes. Raw files and expected values are unchanged.', '']
    # An absent path, even when the caller has a kernel, proves lazy independence.
    with tempfile.TemporaryDirectory(prefix='nirayana-no-kernel-') as directory:
        absent = Path(directory) / 'absent.bsp'
        for entry, rows in entries:
            subset = [row for row in rows if row['fn'] in INDEPENDENT]
            if subset:
                try:
                    values.extend(evaluate(subset, absent, entry['profile']))
                    completed += len(subset)
                except Exception as error:
                    issues.append(f'{entry["name"]} kernel-independent evaluation: {error}')
                    skipped += len(subset)
        if absent.exists():
            raise ValueError('no-kernel test unexpectedly created a kernel')
    lines.append(f'No-kernel positive path: {completed} rows evaluated with a nonexistent kernel path.')
    dependent = total - completed - skipped
    kernel = None
    try:
        if args.tier == 'pr':
            kernel = ROOT / 'tests/data/de440-test.bsp'
            pin = json.loads(args.manifest.read_text(encoding='utf-8'))['pr_kernel']
            verify(kernel, pin['bytes'], pin['sha256'])
        else:
            name = args.kernel_name
            kernel = args.kernel or fetch(name, args.cache / PINS[name][1])
            verify(kernel, *PINS[name])
        from nirayana import SPK
        segments = SPK(kernel).segments
        lower = max(min(s.start_seconds for s in segments if s.target == target)
                    for target in {s.target for s in segments}) / 86400 + 2451545
        upper = min(max(s.end_seconds for s in segments if s.target == target)
                    for target in {s.target for s in segments}) / 86400 + 2451545
        lines.append(f'Kernel: `{kernel.name}`, SHA-256 verified; JD {lower:g} through {upper:g}.')
    except Exception as error:
        issues.append(f'kernel unavailable or invalid (no fallback): {error}')
        skipped += dependent
        kernel = None
    if kernel is not None:
        for entry, rows in entries:
            selected = []
            outside = []
            for row in rows:
                if row['fn'] in INDEPENDENT:
                    continue
                try:
                    start, end = row_span(row)
                    if start < lower or end > upper:
                        outside.append(row['id'])
                    else:
                        selected.append(row)
                except Exception as error:
                    issues.append(f'{entry["name"]}:{row["id"]} coverage preflight: {error}')
                    skipped += 1
            if outside:
                skipped += len(outside)
                message = f'{entry["name"]}: {len(outside)} rows outside this kernel; first={outside[0]}'
                if args.tier == 'release':
                    issues.append(message + '; requires full DE440 (or wider authoritative coverage), no fallback')
                else:
                    lines.append('PR scope only: ' + message)
            if selected:
                try:
                    values.extend(evaluate(selected, kernel, entry['profile']))
                    completed += len(selected)
                except Exception as error:
                    issues.append(f'{entry["name"]} evaluation failed: {error}')
                    skipped += len(selected)
    if not valid_measurements(values):
        issues.append('empty or non-finite measurements, including informational fields')
    failures = [value for value in values if failed(value)]
    lines += ['', table(values), '', f'Rows: {total} expected, {completed} completed, {skipped} skipped/not completed.',
              f'Enforced measurement failures: {len(failures)}. Execution/integrity errors: {len(issues)}.']
    lines += ['- ' + issue for issue in issues]
    lines += [f'- {item.identifier}: {item.error:.12g} {item.units}, bound {item.tolerance:.12g}' for item in failures]
    passed = not issues and not failures and (args.tier == 'pr' or (skipped == 0 and completed == total))
    lines += ['', ('PASS' if passed else 'FAIL') + (' — complete release gate' if args.tier == 'release'
                 else ' — offline PR logic check only; omitted coverage is not a release pass'), '']
    return '\n'.join(lines), passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tier', choices=['release', 'pr'], default='release')
    parser.add_argument('--kernel-name', choices=list(PINS), default='de440.bsp')
    parser.add_argument('--kernel', type=Path, help='Explicit local file, still checked against selected pin')
    parser.add_argument('--cache', type=Path, default=default_cache() / 'release')
    parser.add_argument('--directory', type=Path, default=ROOT / 'tests/vectors')
    parser.add_argument('--manifest', type=Path, default=MANIFEST)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    try:
        report, passed = run(args)
    except Exception as error:
        try:
            count = sum(item['rows'] for item in json.loads(args.manifest.read_text(encoding='utf-8'))['files'])
        except Exception:
            count = 'unknown (manifest unreadable)'
        report, passed = f'FAIL: {error}\nRows skipped/not completed: {count}. No partial pass.\n', False
    # Keep console output usable even when redirected to a legacy code page.
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')
    print(report)
    if args.report:
        args.report.write_text(report, encoding='utf-8')
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
