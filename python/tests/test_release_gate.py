# SPDX-License-Identifier: MIT
"""Release tooling failure tests; numerical inputs remain recorded external keys."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import release_gate as gate


def fixture(tmp_path, files=('calendar-horizons.jsonl', 'positions-horizons.jsonl')):
    entries = []
    for name in files:
        row = json.loads((ROOT / 'tests/vectors' / name).read_text().splitlines()[0])
        path = tmp_path / name
        path.write_text(json.dumps(row) + '\n')
        entries.append(dict(name=name, rows=1, profile='standard', validation_set='truth',
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps({'files': entries}))
    return argparse.Namespace(directory=tmp_path, manifest=manifest, tier='release',
                              kernel=tmp_path / 'missing.bsp', kernel_name='de440s.bsp', cache=tmp_path / 'cache')


def test_missing_kernel_is_not_partial_pass(tmp_path):
    report, passed = gate.run(fixture(tmp_path))
    assert not passed
    assert '2 expected, 1 completed, 1 skipped/not completed' in report
    assert 'no fallback' in report


def test_failed_download_counts_omitted_rows(tmp_path, monkeypatch):
    args = fixture(tmp_path)
    args.kernel = None
    def fail(*args):
        raise OSError('network unavailable')
    monkeypatch.setattr(gate, 'fetch', fail)
    report, passed = gate.run(args)
    assert not passed and '1 skipped/not completed' in report and 'network unavailable' in report


def test_corrupt_kernel_never_downloads_replacement(tmp_path, monkeypatch):
    args = fixture(tmp_path)
    args.kernel.write_bytes(b'invalid')
    monkeypatch.setattr(gate, 'fetch', lambda *args: pytest.fail('unexpected fallback'))
    report, passed = gate.run(args)
    assert not passed and 'no fallback' in report


@pytest.mark.parametrize('fault', ['missing', 'extra', 'hash', 'unknown', 'empty', 'count'])
def test_inventory_rejects_incomplete_or_changed_data(tmp_path, fault):
    args = fixture(tmp_path)
    path = tmp_path / 'calendar-horizons.jsonl'
    manifest = json.loads(args.manifest.read_text())
    if fault == 'missing':
        path.unlink()
    elif fault == 'extra':
        (tmp_path / 'new.jsonl').write_text(path.read_text())
    elif fault == 'hash':
        path.write_text(path.read_text() + '\n')
    elif fault == 'count':
        manifest['files'][0]['rows'] += 1
    else:
        row = json.loads(path.read_text())
        row['fn'] = 'unimplemented_function'
        path.write_text('' if fault == 'empty' else json.dumps(row) + '\n')
        manifest['files'][0]['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    args.manifest.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        gate.inventory(args.directory, args.manifest)


@pytest.mark.skip(reason="comparison vectors are held outside this release")
def test_three_independent_files_never_open_kernel(tmp_path, monkeypatch):
    import nirayana
    def forbidden(*args, **kwargs):
        pytest.fail('kernel constructor reached for independent calculation')
    monkeypatch.setattr(nirayana, 'SPK', forbidden)
    monkeypatch.setattr(nirayana, 'Ephemeris', forbidden)
    entries = gate.inventory(ROOT / 'tests/vectors', gate.MANIFEST)
    names = {'m1-delta-t-reference.jsonl', 'm3-sidereal-time-reference.jsonl', 'm3-angles-reference.jsonl'}
    count = 0
    for entry, rows in entries:
        if entry['name'] in names:
            values = gate.evaluate(rows, tmp_path / 'absent.bsp', entry['profile'])
            assert values and not any(gate.failed(value) for value in values)
            count += len(rows)
    assert count == 31 + 256 + 760


def test_historical_horizons_rows_require_full_kernel():
    rows = gate.load_vectors([ROOT / 'tests/vectors/positions-horizons-full.jsonl'])
    spans = [gate.row_span(row) for row in rows]
    assert min(span[0] for span in spans) < 2396752.5
    assert max(span[1] for span in spans) > 2506352.5


def test_nonfinite_information_cannot_hide_execution_fault():
    # Reported finite convention differences may be informational; a NaN/Inf is not.
    value = gate.Measurement('delta_t', 's', 'synthetic-tooling-check', float('inf'), 1, informational=True)
    assert not gate.valid_measurements([value])


def test_same_size_hash_mismatch_is_loud_and_has_no_fallback(tmp_path, monkeypatch):
    args = fixture(tmp_path)
    args.kernel.write_bytes(b'bad')
    monkeypatch.setattr(gate, 'PINS', {'de440s.bsp': (3, hashlib.sha256(b'pin').hexdigest())})
    monkeypatch.setattr(gate, 'fetch', lambda *args: pytest.fail('unexpected fallback'))
    report, passed = gate.run(args)
    assert not passed and 'SHA-256 mismatch' in report and '1 skipped/not completed' in report
