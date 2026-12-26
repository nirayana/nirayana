# SPDX-License-Identifier: MIT
"""Validate shared reference vectors and write reproducible error tables."""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass, replace
from decimal import Decimal
import json
import math
from pathlib import Path
import sys

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "python"))


@dataclass(frozen=True)
class Measurement:
    function: str
    units: str
    identifier: str
    error: float
    tolerance: float
    printed_rounding: float = 0.0
    printed_error: float = 0.0
    validation_set: str = "truth"
    boundary_changes: tuple[bool, ...] = ()
    informational: bool = False
    latitude_band: str | None = None
    body: str | None = None

    def __post_init__(self) -> None:
        finite_number(self.tolerance, "tolerance", nonnegative=True)
        if not math.isfinite(self.error):
            object.__setattr__(self, "error", math.inf)


def finite_number(value: object, name: str, *, nonnegative: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if nonnegative and value < 0:
        raise ValueError(f"{name} must be nonnegative")
    return float(value)


def julian_date(raw: object):
    from nirayana import JulianDate
    if isinstance(raw, dict):
        return JulianDate(**raw)
    return JulianDate.from_value(finite_number(raw, "Julian day"))


def delta_t_model(row: dict):
    """Resolve exactly one explicit selector without hiding malformed overrides."""
    from nirayana import ConstantDeltaT, DefaultDeltaT
    conventions, inputs = row["conventions"], row["input"]
    selectors = [conventions[key] for key in ("delta_t_model", "model") if key in conventions]
    if "delta_t_seconds" in inputs:
        selectors.append({"kind": "constant", "seconds": inputs["delta_t_seconds"]})
    if len(selectors) > 1:
        raise ValueError("multiple delta T model selectors")
    specification = selectors[0] if selectors else "default"
    if specification == "default":
        specification = {"kind": "default"}
    if not isinstance(specification, dict):
        raise ValueError("conventions.model is reserved for a delta T model object or 'default'; "
                         "put oracle descriptions in source.reference and select physics with delta_t_model")
    kind = specification.get("kind")
    if kind == "constant":
        if set(specification) != {"kind", "seconds"}:
            raise ValueError("constant delta T requires only kind and seconds")
        return ConstantDeltaT(finite_number(specification["seconds"], "constant delta T"))
    if kind == "default":
        options = {key: value for key, value in specification.items() if key != "kind"}
        if set(options) - {"extrapolation_join", "observation_start"}:
            raise ValueError("unsupported default delta T option")
        if "observation_start" in options:
            options["observation_start"] = julian_date(options["observation_start"])
        return DefaultDeltaT(**options)
    raise ValueError(f"unsupported delta T model kind {kind!r}")


def vector_instant(row: dict):
    from nirayana import Instant
    return Instant(julian_date(row["input"]["ut_jd"]), delta_t=delta_t_model(row))


def expected_fields(row: dict, allowed: set[str]) -> dict:
    expected = row["expect"]
    if not isinstance(expected, dict) or not expected or set(expected) - allowed:
        raise ValueError(f"{row['fn']} has empty or unsupported expected fields")
    return expected


def evaluate_delta_t(row: dict) -> Measurement:
    expected = expected_fields(row, {"seconds"})
    actual = delta_t_model(row).seconds(julian_date(row["input"]["ut_jd"]))
    error = abs(actual - finite_number(expected["seconds"], "expected delta T"))
    return Measurement("delta_t", "s", row["id"], error,
                       row["conventions"]["absolute_tolerance_seconds"])


def evaluate_time(row: dict) -> list[Measurement]:
    conventions = row["conventions"]
    if conventions.get("observer", "geocenter") != "geocenter":
        raise ValueError("time vectors require observer geocenter")
    if conventions.get("erfa_version", "2.0.1") != "2.0.1":
        raise ValueError("time vectors require ERFA 2.0.1")
    expected = expected_fields(row, {"tt_jd", "tdb_jd", "tdb_minus_tt_seconds", "delta_t_seconds"})
    instant = vector_instant(row)
    measurements = []
    for field, raw in expected.items():
        if field in {"tt_jd", "tdb_jd"}:
            actual = getattr(instant, field[:-3])
            target = julian_date(raw)
            if isinstance(raw, dict):
                error = abs((actual.day_number - target.day_number) * 86400.0
                            + (actual.hour - target.hour) * 3600.0)
            else:
                error = abs(actual.value - target.value) * 86400.0
        else:
            error = abs(getattr(instant, field) - finite_number(raw, field))
        measurements.append(Measurement("time", f"s ({field})", f"{row['id']}.{field}", error,
                                        conventions.get("absolute_tolerance_seconds", 0.0)))
    return measurements


def evaluate_ayanamsa(row: dict) -> Measurement:
    from nirayana import Ayanamsa
    expected = expected_fields(row, {"degrees"})
    inputs, conventions = row["input"], row["conventions"]
    epoch = julian_date(inputs["epoch_jd"]) if "epoch_jd" in inputs else None
    definition = Ayanamsa(inputs["name"], epoch, inputs.get("epoch_degrees"),
                          conventions.get("include_nutation", False), inputs.get("anchor_mode", "explicit"))
    actual = definition.degrees(vector_instant(row))
    target = finite_number(expected["degrees"], "expected ayanamsa")
    error = abs((actual-target+180.0) % 360.0-180.0) * 3600.0
    return Measurement("ayanamsa", "arcsec", row["id"], error,
                       conventions.get("absolute_tolerance_arcsec", 0.1))


def evaluate_position(ephemeris: object, row: dict) -> list[Measurement]:
    """Adapt M2's spherical API while preserving each row's UT1/TT convention."""
    fields = {"longitude", "latitude", "distance", "longitude_speed", "latitude_speed", "distance_speed"}
    expected = expected_fields(row, fields)
    conventions = row["conventions"]
    options = {key: value for key, value in conventions.items()
               if key not in {"delta_t_model", "absolute_tolerances"}}
    allowed = {"origin", "frame", "equinox", "light_time", "solar_deflection", "aberration",
               "precession_nutation", "planet_reference", "speed_step_seconds",
               "light_time_tolerance_seconds", "light_time_max_iterations", "deflection_limiter"}
    if set(options) - allowed:
        raise ValueError("unsupported position convention")
    if "zodiac" in row["input"]:
        options["zodiac"] = row["input"]["zodiac"]
    instant = vector_instant(row)
    method = getattr(ephemeris, "position", None)
    if not callable(method):
        raise ValueError("position evaluation requires the M2 Ephemeris.position API")
    tolerances = conventions.get("absolute_tolerances", {})
    if not isinstance(tolerances, dict) or set(tolerances) - fields:
        raise ValueError("unsupported position tolerance fields")
    for field, value in tolerances.items():
        finite_number(value, f"{field} tolerance", nonnegative=True)
    body = row["input"]["body"]
    angular = (0.05 if 1900 <= instant.ut.decimal_year() < 2101 else 0.5) / 3600.0
    defaults = {"longitude": angular, "latitude": angular, "longitude_speed": 1e-5}
    if body in {"mean_node", "true_node"}:
        defaults["longitude"] = (0.5 if body == "mean_node" else 1.0) / 3600.0
    missing = set(expected) - set(tolerances) - set(defaults)
    if missing:
        raise ValueError(f"explicit position tolerances required for {sorted(missing)}")
    result = method(body, instant, **options)
    measurements = []
    for field, raw in expected.items():
        target = finite_number(raw, field)
        actual = finite_number(getattr(result, field), f"actual {field}")
        error = actual - target
        if field == "longitude":
            error = (error + 180.0) % 360.0 - 180.0
        unit = "au" if field.startswith("distance") else "deg"
        if field.endswith("_speed"):
            unit += "/day"
        boundaries = ()
        if field == "longitude" and conventions.get("frame", "ecliptic") == "ecliptic":
            boundaries = tuple(math.floor((actual % 360.0)/width) != math.floor((target % 360.0)/width)
                               for width in (30.0, 360.0/27.0, 360.0/108.0, 0.5))
        measurements.append(Measurement("position", f"{unit} ({field})", f"{row['id']}.{field}",
                                        abs(error), tolerances.get(field, defaults.get(field)),
                                        boundary_changes=boundaries))
    return measurements


def evaluate_sidereal_time(row: dict) -> list[Measurement]:
    from nirayana import sidereal_time
    expected = expected_fields(row, {"hours"})
    conventions = row["conventions"]
    if set(conventions) - {"delta_t_model", "iau", "absolute_tolerance_seconds"}:
        raise ValueError("unsupported sidereal time convention")
    if conventions.get("iau", "2006/2000A") != "2006/2000A":
        raise ValueError("sidereal time requires IAU 2006/2000A")
    inputs = row["input"]
    actual = sidereal_time(vector_instant(row), kind=inputs["kind"], longitude=inputs.get("longitude", 0.0))
    target = finite_number(expected["hours"], "expected hours")
    error = abs((actual-target+12.0) % 24.0-12.0)*3600.0
    return [Measurement("sidereal_time", "s", row["id"], error,
                        conventions.get("absolute_tolerance_seconds", 0.01))]


def evaluate_angles(row: dict) -> list[Measurement]:
    from nirayana import angles, AngleError, PolarLocationError, UndefinedAscendantError, PositionError
    expected = expected_fields(row, {"ascendant", "mc", "armc", "whole_sign_cusps", "error"})
    conventions, inputs = row["conventions"], row["input"]
    if set(conventions) - {"delta_t_model", "obliquity", "sidereal_time", "iau", "absolute_tolerance_arcsec"}:
        raise ValueError("unsupported angle convention")
    if (conventions.get("obliquity", "true") != "true" or conventions.get("sidereal_time", "GAST") != "GAST"
            or conventions.get("iau", "2006/2000A") != "2006/2000A"):
        raise ValueError("angles require true obliquity and IAU 2006/2000A GAST")
    latitude = finite_number(inputs["latitude"], "latitude")
    band = "polar" if abs(latitude) >= 66 else "nonpolar"
    instant = vector_instant(row)
    if "error" in expected:
        if set(expected) != {"error"} or expected["error"] not in {"polar_location", "undefined_ascendant", "invalid_input"}:
            raise ValueError("invalid angle error expectation")
        status = None
        try:
            angles(instant, latitude=latitude, longitude=inputs["longitude"], zodiac=inputs.get("zodiac"))
        except PolarLocationError:
            status = "polar_location"
        except UndefinedAscendantError:
            status = "undefined_ascendant"
        except (AngleError, PositionError):
            status = "invalid_input"
        return [Measurement("angles", "status", row["id"], float(status != expected["error"]), 0.0, latitude_band=band)]
    if not {"ascendant", "mc", "armc"} <= set(expected):
        raise ValueError("angles require ascendant, mc and armc expectations")
    result = angles(instant, latitude=latitude, longitude=inputs["longitude"], zodiac=inputs.get("zodiac"))
    tolerance = conventions.get("absolute_tolerance_arcsec", 0.5)
    items = []
    for field in ("ascendant", "mc", "armc"):
        actual = finite_number(getattr(result, field), field)
        target = finite_number(expected[field], f"expected {field}")
        error = abs((actual-target+180.0) % 360.0-180.0)*3600.0
        items.append(Measurement("angles", f"arcsec ({field})", f"{row['id']}.{field}", error, tolerance, latitude_band=band))
    if "whole_sign_cusps" in expected:
        cusps = expected["whole_sign_cusps"]
        if not isinstance(cusps, list) or len(cusps) != 12:
            raise ValueError("whole_sign_cusps must have length 12")
        for index, target in enumerate(cusps):
            target = finite_number(target, "cusp")
            if not 0 <= target < 360 or target % 30 != 0:
                raise ValueError("cusps must be exact sign boundaries in [0,360)")
            error = abs((result.whole_sign_cusps[index]-target+180.0) % 360.0-180.0)*3600.0
            items.append(Measurement("angles", "arcsec (cusp)", f"{row['id']}.cusp-{index+1}", error, 0.0, latitude_band=band))
    return items


def event_configuration(row: dict):
    """Parse pinned event conventions; reject unknown controls rather than ignore them."""
    from nirayana import EventOptions, Observer, Instant
    inputs, conventions = row['input'], row['conventions']
    options = {k: v for k, v in conventions.items() if k not in {'delta_t_model','absolute_tolerance_seconds','absolute_tolerance_arcsec'}}
    if set(options) - set(EventOptions.__dataclass_fields__):
        raise ValueError('unsupported event convention')
    for name in ('absolute_tolerance_seconds','absolute_tolerance_arcsec'):
        finite_number(conventions.get(name,2.0), name, nonnegative=True)
    model = delta_t_model(row)
    observer = Observer(inputs['latitude'], inputs['longitude'], inputs['elevation_m'])
    return (Instant(julian_date(inputs['after_ut_jd']), model), observer,
            EventOptions(**options), model)


def evaluate_event(ephemeris: object, row: dict) -> list[Measurement]:
    from nirayana import Instant
    expected = expected_fields(row, {'status', 'ut_jd', 'reason'})
    status = expected['status']
    fields = {'status', 'ut_jd'} if status == 'event' else {'status', 'reason'} if status == 'no_event' else {'status'}
    if status not in {'event', 'always_above', 'always_below', 'no_event'} or set(expected) != fields:
        raise ValueError('event status requires exactly its time or no_event reason')
    if status == 'no_event' and expected['reason'] not in {'opposite_event_only', 'tangency'}:
        raise ValueError('unsupported no_event reason')
    after, observer, options, model = event_configuration(row)
    body, function = row['input']['body'], row['fn']
    band = 'abs(latitude)<60' if abs(observer.latitude) < 60 else 'abs(latitude)>=60'
    result = getattr(ephemeris, 'next_'+function)(body, after, observer,
        window_days=row['input']['window_days'], options=options, delta_t=model)
    def measurement(unit, field, error, tolerance):
        return Measurement(function, unit, row['id']+'.'+field, error, tolerance,
                           latitude_band=band, body=body)
    items = [measurement('status', 'status', float(result.status != status), 0)]
    if status == 'no_event':
        items.append(measurement('reason', 'reason', float(result.reason != expected['reason']), 0))
    if status == 'event':
        target = julian_date(expected['ut_jd'])
        elapsed = (target.day_number-after.ut.day_number)*86400+(target.hour-after.ut.hour)*3600
        if not 0 < elapsed <= finite_number(row['input']['window_days'],'window_days')*86400:
            raise ValueError('expected event must lie in (start,end]')
        if abs(observer.latitude) < 60:
            error = (abs((result.time.ut.day_number-target.day_number)*86400
                         +(result.time.ut.hour-target.hour)*3600) if result.status == 'event' else math.inf)
            items.append(measurement('s', 'ut_jd', error, row['conventions'].get('absolute_tolerance_seconds',2.0)))
        else:
            residual = abs(ephemeris.event_altitude(body,Instant(target,model),observer,options)[2])*3600
            items.append(measurement('arcsec (altitude)', 'altitude', residual, row['conventions'].get('absolute_tolerance_arcsec',2.0)))
    return items



def eclipse_configuration(row):
    from nirayana import EclipseOptions, Instant
    inputs,conventions = row['input'],row['conventions']
    if set(inputs)-{'after_ut_jd','end_ut_jd','window_days','delta_t_seconds'}:
        raise ValueError('unsupported eclipse input field')
    metadata={'delta_t_model','absolute_tolerance_seconds','shadow_rule'}
    if set(conventions)-set(EclipseOptions.__dataclass_fields__)-metadata:
        raise ValueError('unsupported eclipse convention')
    tolerance=finite_number(conventions.get('absolute_tolerance_seconds',60),'absolute_tolerance_seconds',nonnegative=True)
    parameters={k:v for k,v in conventions.items() if k not in metadata}
    if 'shadow_rule' in conventions:
        if 'shadow_enlargement' in parameters: raise ValueError('duplicate shadow selector')
        parameters['shadow_enlargement']=conventions['shadow_rule']
    model=delta_t_model(row)
    return Instant(julian_date(inputs['after_ut_jd']),model),EclipseOptions(**parameters),model,tolerance


def evaluate_eclipse(ephemeris,row):
    from nirayana import Instant
    after,options,model,tolerance=eclipse_configuration(row)
    body='solar' if row['fn']=='solar_eclipse' else 'lunar'
    expected=row['expect']; fn=row['fn']; items=[]
    if 'end_ut_jd' in row['input']:
        if 'window_days' in row['input']: raise ValueError('enumeration uses end_ut_jd, not window_days')
        expected_fields(row,{'events','count'})
        if 'events' not in expected or not isinstance(expected['events'],list): raise ValueError('enumeration requires events array')
        end=Instant(julian_date(row['input']['end_ut_jd']),model)
        actual=ephemeris.eclipses(after,end,body=body,options=options,delta_t=model)
        count=expected.get('count',len(expected['events']))
        if type(count) is not int or count!=len(expected['events']): raise ValueError('count must equal events length')
        items.append(Measurement(fn,'count',row['id']+'.count',abs(len(actual)-count),0))
        pairs=[(str(i),actual[i] if i<len(actual) else None,target) for i,target in enumerate(expected['events'])]
    else:
        expected_fields(row,{'kind','tt_jd','ut_jd','greatest_tt_jd','greatest_ut_jd','maximum_tt_jd','maximum_ut_jd','status'})
        actual=getattr(ephemeris,'next_'+fn)(after,window_days=row['input'].get('window_days',370),options=options,delta_t=model)
        if expected=={'status':'no_event'}:
            return [Measurement(fn,'status',row['id'],float(actual is not None),0)]
        pairs=[('event',actual,expected)]
    prior=None
    for suffix,value,target in pairs:
        if not isinstance(target,dict): raise ValueError('eclipse expectation must be an object')
        allowed={'total','partial','penumbral'} if body=='lunar' else {'total','partial','annular','hybrid'}
        kind=target.get('kind')
        if kind not in allowed: raise ValueError('invalid expected eclipse kind')
        prefix='greatest' if body=='solar' else 'maximum'
        valid={'kind','tt_jd','ut_jd',prefix+'_tt_jd',prefix+'_ut_jd'}
        if set(target)-valid: raise ValueError('unsupported eclipse expected field')
        fields=[field for field in target if field!='kind']
        if not fields: raise ValueError('expected eclipse time is required')
        items.append(Measurement(fn,'type ('+kind+')',row['id']+'.'+suffix+'.kind',float(value is None or value.kind!=kind),0))
        ordered=None
        for field in fields:
            scale='tt' if field.endswith('tt_jd') else 'ut'
            date=julian_date(target[field])
            expected_time=Instant.from_tt(date,model) if scale=='tt' else Instant(date,model)
            key=(expected_time.tt.day_number,expected_time.tt.hour)
            if key <= (after.tt.day_number,after.tt.hour): raise ValueError('expected eclipse must be strictly after start')
            if 'end_ut_jd' in row['input'] and key > (end.tt.day_number,end.tt.hour): raise ValueError('expected eclipse exceeds end')
            if prior is not None and key <= prior: raise ValueError('expected eclipses must be strictly ordered')
            ordered=key
            result=getattr(value.time,scale) if value is not None else None
            error=abs((result.day_number-date.day_number)*86400+(result.hour-date.hour)*3600) if result else math.inf
            items.append(Measurement(fn,'s '+scale.upper()+' ('+kind+')',row['id']+'.'+suffix+'.'+field,error,tolerance))
        prior=ordered
    return items

def evaluate_calendar(row: dict) -> Measurement:
    """Evaluate recorded JPL calendar anchors with exact field comparisons."""
    from nirayana import CalendarDate
    inputs, expected = row["input"], row["expect"]
    calendar = row["conventions"]["calendar"]
    if inputs["direction"] == "to_jd":
        date = CalendarDate(inputs["year"], inputs["month"], inputs["day"], inputs["hour"], calendar)
        actual = date.to_julian_date()
        target = julian_date(expected["jd"])
        error = float(actual != target if isinstance(expected["jd"], dict) else actual.value != target.value)
    elif inputs["direction"] == "from_jd":
        raw = inputs["jd"]
        date = julian_date(raw).to_calendar(calendar)
        error = float(any(getattr(date, key) != expected[key] for key in ("year", "month", "day", "hour")))
    else:
        raise ValueError("calendar direction must be to_jd or from_jd")
    if "weekday" in expected:
        error = max(error, float(date.day_of_week != expected["weekday"]))
    return Measurement("calendar", "field mismatch", row["id"], error, 0.0)


def evaluate_spk(kernel: object, row: dict) -> Measurement:
    """Evaluate one published component without replacing its expected value."""
    if row["fn"] != "spk":
        raise ValueError(f"unsupported vector function {row['fn']!r}")
    state = kernel.state(**row["input"])
    component = row["expect"]["component"]
    convention = row["conventions"]
    factor = convention["astronomical_unit_km"]
    actual = (state.position + state.velocity)[component - 1] / factor
    if component > 3:
        actual *= 86400.0
    error = abs(actual - row["expect"]["value"])
    if not math.isfinite(error):
        error = math.inf
    original_decimal = row.get("source", {}).get("line", "").split()
    printed_error = float(abs(Decimal.from_float(actual) - Decimal(original_decimal[-1]))) if original_decimal else error
    return Measurement("spk", convention["units"], row["id"], error,
                       convention["tolerance"], convention.get("printed_rounding", 0.0), printed_error)


def _set_report(measurements: list[Measurement], title: str = "Vector validation") -> str:
    """Summarize absolute errors using the nearest-rank 99th percentile."""
    groups: dict[tuple[str, str], list[Measurement]] = defaultdict(list)
    for item in measurements:
        groups[item.function, item.units].append(item)
    lines = [f"# {title}", "", "| Function | Unit | Count | Maximum error | 99th percentile | Failures |",
             "| --- | --- | ---: | ---: | ---: | ---: |"]
    for (function, units), items in sorted(groups.items()):
        errors = sorted(item.error for item in items)
        percentile = errors[max(0, math.ceil(0.99 * len(errors)) - 1)]
        failures = sum(item.error > item.tolerance for item in items)
        lines.append(f"| {function} | {units} | {len(items)} | {max(errors):.17g} | {percentile:.17g} | {failures} |")
    failures = [item for item in measurements if item.error > item.tolerance]
    if failures:
        lines.extend(["", "Failing vectors:", ""])
        lines.extend(f"- `{item.identifier}`: {item.error:.17g} {item.units}, tolerance {item.tolerance:.17g}" for item in failures)
    printed = [item for item in measurements if item.printed_rounding > 0]
    if printed:
        count = sum(item.printed_error > item.printed_rounding for item in printed)
        lines.extend(["", f"{count} of {len(printed)} components differ beyond half the final printed decimal.",
                      "JPL prints 20 decimals but its documented comparison tolerance is 1e-13 au or au/day.",
                      "The table applies that published tolerance; it does not claim agreement to every printed digit."])
    lines.append("")
    return "\n".join(lines)


def failed(item: Measurement) -> bool:
    return not item.informational and item.validation_set != "parity" and item.error > item.tolerance


def markdown_report(measurements: list[Measurement], title: str = "Vector validation") -> str:
    sections = [f"# {title}", ""]
    for name in ("truth", "reference_jpl", "parity"):
        items = [item for item in measurements if item.validation_set == name and not item.informational]
        if not items:
            continue
        section = _set_report(items, f"Validation set: {name}")
        if name == "parity":
            section = section.replace("Failures", "Beyond accuracy bounds (descriptive)").replace("Failing vectors:", "Rows beyond accuracy bounds (not failures):")
            # Avoid listing tens of thousands of expected analytic-mode deviations.
            section = section.split("Rows beyond accuracy bounds")[0]
            section += "\nParity is descriptive; accuracy bounds do not determine pass/fail.\n\n"
            section += "| Field | Count | P50 | P90 | P99 | Maximum |\n| --- | ---: | ---: | ---: | ---: | ---: |\n"
            groups = defaultdict(list)
            for item in items:
                groups[(item.function, item.units)].append(item.error)
            for (function, units), values in sorted(groups.items()):
                values.sort()
                quantiles = [values[max(0, math.ceil(len(values)*fraction)-1)] for fraction in (0.5, 0.9, 0.99, 1)]
                section += f"| {function} {units} | {len(values)} | " + " | ".join(f"{v:.12g}" for v in quantiles) + " |\n"
            changes = [item.boundary_changes for item in items if item.boundary_changes]
            section += f"\nBoundary changes in {len(changes)} ecliptic longitude rows:\n\n"
            section += "| Sign | Nakshatra | Pada | D60 |\n| ---: | ---: | ---: | ---: |\n| "
            section += " | ".join(str(sum(row[i] for row in changes)) for i in range(4)) + " |\n"
        sections.append(section.replace("# Validation", "## Validation", 1))
        for band in ("nonpolar", "polar"):
            subset = [item for item in items if item.latitude_band == band]
            if subset:
                table = _set_report(subset, f"Angles {band}: {name}")
                if name == "parity":
                    table = table.replace("Failures", "Beyond bounds (descriptive)").split("Failing vectors:")[0]
                sections.append(table.replace("# Angles", "### Angles", 1))
        event_groups = sorted({(item.body,item.latitude_band) for item in items if item.body is not None})
        for body, band in event_groups:
            subset = [item for item in items if item.body == body and item.latitude_band == band]
            table = _set_report(subset, f"Events {body}, {band}: {name}")
            if name == 'parity':
                table = table.replace('Failures','Beyond bounds (descriptive)').split('Failing vectors:')[0]
            sections.append(table.replace('# Events','### Events',1))
    descriptive = [item for item in measurements if item.informational]
    if descriptive:
        section = _set_report(descriptive, "Informational reference rates")
        section = section.replace("Failures", "Beyond bounds (informational)").split("Failing vectors:")[0]
        sections.append(section.replace("# Informational", "## Informational", 1))
        sections.append("Reference rates are informational by explicit request; truth-set rate checks remain enforced.\n")
    return "\n".join(sections)


def load_vectors(paths: list[Path], *, default_validation_set: str | None = None) -> list[dict]:
    if default_validation_set not in {None, "truth", "reference_jpl", "parity"}:
        raise ValueError("unsupported default validation set")
    rows = []
    for path in paths:
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("each vector row must be an object")
                if default_validation_set is not None:
                    row.setdefault("validation_set", default_validation_set)
                rows.append(row)
    return rows


def evaluate_vectors(rows: list[dict], kernel_path: Path, *, reference_rates_informational: bool = False) -> list[Measurement]:
    from nirayana import Ephemeris, SPK
    kernel = ephemeris = None
    measurements = []
    for row in rows:
        try:
            function = row["fn"]
            if function == "calendar":
                items = [evaluate_calendar(row)]
            elif function == "delta_t":
                items = [evaluate_delta_t(row)]
            elif function == "time":
                items = evaluate_time(row)
            elif function == "sidereal_time":
                items = evaluate_sidereal_time(row)
            elif function == "angles":
                items = evaluate_angles(row)
            elif function == "ayanamsa":
                items = [evaluate_ayanamsa(row)]
            elif function == "spk":
                if kernel is None:
                    kernel = SPK(kernel_path)
                items = [evaluate_spk(kernel, row)]
            elif function in {"solar_eclipse", "lunar_eclipse"}:
                if ephemeris is None:
                    ephemeris = Ephemeris(kernel_path)
                items = evaluate_eclipse(ephemeris,row)
            elif function in {"rise", "set"}:
                if ephemeris is None:
                    ephemeris = Ephemeris(kernel_path)
                items = evaluate_event(ephemeris, row)
            elif function == "position":
                if not callable(getattr(Ephemeris, "position", None)):
                    raise ValueError("position evaluation requires the M2 Ephemeris.position API")
                if ephemeris is None:
                    ephemeris = Ephemeris(kernel_path)
                items = evaluate_position(ephemeris, row)
            else:
                raise ValueError(f"unsupported vector function {function!r}")
            validation_set = row.get("validation_set", "truth")
            if validation_set not in {"truth", "reference_jpl", "parity"}:
                raise ValueError(f"unsupported validation set {validation_set!r}")
            measurements.extend(replace(item, validation_set=validation_set,
                informational=reference_rates_informational and validation_set == "reference_jpl"
                    and item.function == "position" and item.identifier.endswith("_speed")) for item in items)
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise ValueError(f"vector {row.get('id', '<missing id>')!r}: {error}") from error
    return measurements


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", type=Path, default=REPOSITORY / "tests/data/de440-test.bsp")
    parser.add_argument("--vectors", type=Path, nargs="+", default=[REPOSITORY / "tests/vectors/spk-testpo.jsonl"])
    parser.add_argument("--report", type=Path, default=REPOSITORY / "docs/VALIDATION-SPK.md")
    parser.add_argument("--reference-rates-informational", action="store_true",
                        help="report reference_jpl position rates without enforcing their bounds; truth remains strict")
    parser.add_argument("--validation-set", choices=("truth", "reference_jpl", "parity"),
                        help="set identity for rows without validation_set; preserves explicit row identities")
    args = parser.parse_args()
    try:
        measurements = evaluate_vectors(load_vectors(args.vectors, default_validation_set=args.validation_set), args.kernel,
                                        reference_rates_informational=args.reference_rates_informational)
        report = markdown_report(measurements)
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report)
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")
    print(report)
    if not measurements or any(failed(item) for item in measurements):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
