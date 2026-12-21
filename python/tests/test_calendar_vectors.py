# SPDX-License-Identifier: MIT
"""Independent calendar epochs extracted from recorded JPL Horizons queries."""
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from validate_vectors import evaluate_calendar, load_vectors, markdown_report


def test_shared_calendar_vectors():
    rows = load_vectors([ROOT / "tests/vectors/calendar-horizons.jsonl"])
    measurements = [evaluate_calendar(row) for row in rows]
    assert len(measurements) == 12
    print(markdown_report(measurements, "JPL calendar anchors"))
    assert all(item.error == 0 for item in measurements)
