# SPDX-License-Identifier: MIT
"""Structural controls for vector dispatch, model selection and comparisons."""
from copy import deepcopy
import json
import math
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from validate_vectors import (delta_t_model, evaluate_calendar, evaluate_delta_t,
                              evaluate_position, evaluate_time, evaluate_vectors)
from nirayana import CalendarDate, ConstantDeltaT, DefaultDeltaT


def row(function="delta_t", seconds=72.0):
    return {"id": "structural", "fn": function,
            "input": {"ut_jd": {"day_number": 2451545, "hour": 0.0}},
            "expect": {"seconds": seconds},
            "conventions": {"delta_t_model": {"kind": "constant", "seconds": seconds},
                            "absolute_tolerance_seconds": 0.0}}


@pytest.mark.parametrize("seconds", [72.0, 0.0, -72.0])
def test_constant_delta_t_and_both_jd_forms(seconds):
    vector = row(seconds=seconds)
    assert isinstance(delta_t_model(vector), ConstantDeltaT)
    assert evaluate_delta_t(vector).error == 0
    vector["input"]["ut_jd"] = 2451544.5
    vector["expect"]["seconds"] += 2
    result = evaluate_delta_t(vector)
    assert result.error == 2 and result.error > result.tolerance


def test_default_selectors_and_options():
    vector = row()
    vector["conventions"] = {}
    assert isinstance(delta_t_model(vector), DefaultDeltaT)
    vector["conventions"]["model"] = {"kind": "default", "extrapolation_join": "published_unshifted",
                                        "observation_start": {"day_number": 2451545, "hour": 0}}
    model = delta_t_model(vector)
    assert model.extrapolation_join == "published_unshifted"
    assert model.observation_start.day_number == 2451545


@pytest.mark.parametrize("model", [None, "unrecognized", {}, {"kind": "other"},
    {"kind": "constant"}, {"kind": "constant", "seconds": math.nan},
    {"kind": "constant", "seconds": math.inf}, {"kind": "constant", "seconds": True},
    {"kind": "constant", "seconds": 1, "unused": 2},
    {"kind": "default", "unused": 2}, {"kind": "default", "extrapolation_join": "other"}])
def test_invalid_models_fail(model):
    vector = row()
    vector["conventions"]["delta_t_model"] = model
    with pytest.raises(ValueError):
        evaluate_delta_t(vector)


@pytest.mark.parametrize("selector", ["model", "delta_t_seconds"])
def test_conflicting_selectors_fail(selector):
    vector = row()
    destination = vector["input"] if selector == "delta_t_seconds" else vector["conventions"]
    destination[selector] = 72 if selector == "delta_t_seconds" else "default"
    with pytest.raises(ValueError, match="multiple"):
        evaluate_delta_t(vector)


@pytest.mark.parametrize("value", [-1, math.nan, math.inf, True])
def test_invalid_tolerances_fail(value):
    vector = row()
    vector["conventions"]["absolute_tolerance_seconds"] = value
    with pytest.raises(ValueError, match="tolerance"):
        evaluate_delta_t(vector)


def test_time_split_dates_legacy_override_and_all_output_fields(monkeypatch):
    import erfa
    # Controlled offset verifies comparison plumbing, not astronomical accuracy.
    monkeypatch.setattr(erfa, "dtdb", lambda *args: 36.0)
    vector = row("time")
    vector["expect"] = {"tt_jd": {"day_number": 2451545, "hour": 0.02},
                        "tdb_jd": {"day_number": 2451545, "hour": 0.03},
                        "tdb_minus_tt_seconds": 36.0, "delta_t_seconds": 72.0}
    results = evaluate_time(vector)
    assert len(results) == 4 and all(item.error == 0 for item in results)
    vector["conventions"].pop("delta_t_model")
    vector["input"]["delta_t_seconds"] = 72.0
    assert all(item.error == 0 for item in evaluate_time(vector))
    vector["expect"]["tt_jd"]["hour"] += 1e-8 / 3600
    results = evaluate_time(vector)
    assert results[0].error == pytest.approx(1e-8, abs=1e-14)
    assert results[0].error > results[0].tolerance


def test_time_scalar_jd_and_version_observer_rejections():
    vector = row("time", seconds=0)
    vector["expect"] = {"tt_jd": 2451544.5}
    assert evaluate_time(vector)[0].error == 0
    for key, value in (("observer", "topocenter"), ("erfa_version", "unknown")):
        invalid = deepcopy(vector)
        invalid["conventions"][key] = value
        with pytest.raises(ValueError):
            evaluate_time(invalid)
    vector["expect"]["tt_jd"] += 1 / 86400
    assert evaluate_time(vector)[0].error == pytest.approx(1.0, abs=5e-5)


@pytest.mark.parametrize("expected", [{}, {"unused": 0}, {"seconds": math.nan}])
def test_invalid_expected_values_fail(expected):
    vector = row()
    vector["expect"] = expected
    with pytest.raises(ValueError):
        evaluate_delta_t(vector)


@pytest.mark.parametrize("calendar", ["gregorian", "julian"])
@pytest.mark.parametrize("direction", ["to_jd", "from_jd"])
def test_calendar_weekday_is_checked(calendar, direction):
    date = CalendarDate(2001, 2, 3, 4, calendar)
    jd = date.to_julian_date()
    raw = {"day_number": jd.day_number, "hour": jd.hour}
    fields = {"year": date.year, "month": date.month, "day": date.day, "hour": date.hour}
    inputs, expected = (fields, {"jd": raw}) if direction == "to_jd" else ({"jd": raw}, fields)
    vector = {"id": "roundtrip", "fn": "calendar", "input": {"direction": direction, **inputs},
              "expect": {**expected, "weekday": date.day_of_week}, "conventions": {"calendar": calendar}}
    assert evaluate_calendar(vector).error == 0
    vector["expect"]["weekday"] = (date.day_of_week + 1) % 7
    assert evaluate_calendar(vector).error == 1


class RecordingEphemeris:
    def __init__(self):
        self.calls = []

    def position(self, body, instant, **options):
        self.calls.append((body, instant, options))
        return SimpleNamespace(longitude=0.001, latitude=1.0, distance=2.0,
                               longitude_speed=3.0, latitude_speed=4.0, distance_speed=5.0)


def position_row(seconds=72):
    vector = row("position", seconds)
    vector["input"].update(body="moon", zodiac={"kind": "tropical"})
    vector["expect"] = {"longitude": 360.001, "latitude": 1.0, "distance": 2.0,
                        "longitude_speed": 3.0, "latitude_speed": 4.0, "distance_speed": 5.0}
    vector["conventions"].pop("absolute_tolerance_seconds")
    vector["conventions"].update(origin="geocentric", frame="ecliptic", equinox="true_of_date",
                                 light_time=False, aberration=True, solar_deflection=False,
                                 precession_nutation=True, planet_reference="center",
                                 absolute_tolerances={"distance": 1e-9, "latitude_speed": 1e-6, "distance_speed": 1e-9})
    return vector


def test_position_constant_overrides_are_per_row_and_options_forwarded(monkeypatch):
    monkeypatch.setattr(DefaultDeltaT, "seconds", lambda *args: pytest.fail("constant must bypass default"))
    ephemeris = RecordingEphemeris()
    for seconds in (72, 0, -72):
        results = evaluate_position(ephemeris, position_row(seconds))
        assert len(results) == 6 and all(item.error <= item.tolerance for item in results)
        body, instant, options = ephemeris.calls[-1]
        assert body == "moon" and instant.delta_t_seconds == seconds
        elapsed = ((instant.tt.day_number - instant.ut.day_number) * 86400
                   + (instant.tt.hour - instant.ut.hour) * 3600)
        assert elapsed == pytest.approx(seconds, abs=1e-10)
        assert options == {"zodiac": {"kind": "tropical"}, "origin": "geocentric", "frame": "ecliptic",
                           "equinox": "true_of_date", "light_time": False, "aberration": True,
                           "solar_deflection": False, "precession_nutation": True, "planet_reference": "center"}


def test_position_tolerances_missing_backend_and_nonfinite_result():
    vector = position_row()
    with pytest.raises(ValueError, match="M2"):
        evaluate_position(object(), vector)
    vector["conventions"]["absolute_tolerances"] = {}
    with pytest.raises(ValueError, match="explicit position tolerances"):
        evaluate_position(RecordingEphemeris(), vector)
    vector["expect"] = {"longitude": 1.0}
    assert evaluate_position(RecordingEphemeris(), vector)[0].error > 0.9
    ephemeris = SimpleNamespace(position=lambda *args, **kwargs: SimpleNamespace(longitude=math.nan))
    with pytest.raises(ValueError, match="finite"):
        evaluate_position(ephemeris, vector)


def test_dispatch_without_kernel_and_unknown_function_failure(tmp_path):
    vectors = [row(), {**row("time", 0), "expect": {"tt_jd": 2451544.5}}]
    assert len(evaluate_vectors(vectors, tmp_path / "absent.bsp")) == 2
    vectors.append({"id": "unknown", "fn": "future"})
    with pytest.raises(ValueError, match="unsupported vector function"):
        evaluate_vectors(vectors, tmp_path / "absent.bsp")
    with pytest.raises(ValueError, match="cannot read SPK"):
        evaluate_vectors([position_row()], tmp_path / "absent.bsp")


def test_cli_reports_results_and_exits_nonzero_on_failure(tmp_path):
    vectors, report = tmp_path / "vectors.jsonl", tmp_path / "report.md"
    command = [sys.executable, str(ROOT / "tools/validate_vectors.py"), "--kernel", str(tmp_path / "absent.bsp"),
               "--vectors", str(vectors), "--report", str(report)]
    vector = row()
    vectors.write_text(json.dumps(vector) + "\n")
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "| delta_t | s | 1 | 0 | 0 | 0 |" in report.read_text()
    vector["expect"]["seconds"] += 1
    vectors.write_text(json.dumps(vector) + "\n")
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 1
    assert "| delta_t | s | 1 | 1 | 1 | 1 |" in report.read_text()
