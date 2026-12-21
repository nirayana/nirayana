# SPDX-License-Identifier: MIT
"""Independent JPL keys and structural checks for M2 public conventions."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import astuple
import math
import os
from pathlib import Path
import sys

import pytest

from nirayana import (Ayanamsa, ConstantDeltaT, DefaultDeltaT, Ephemeris, Instant,
                      JulianDate, PositionError, Sidereal, SPKPathError)
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from validate_vectors import evaluate_ayanamsa, evaluate_vectors, failed, load_vectors, markdown_report


@pytest.fixture(scope='module')
def ephemeris():
    return Ephemeris(ROOT / 'tests/data/de440-test.bsp')


@pytest.fixture
def instant():
    return Instant(2451545.0, ConstantDeltaT(64))


def test_jpl_apparent_vectors():
    rows = load_vectors([ROOT / 'tests/vectors/positions-horizons.jsonl'])
    assert len(rows) == 285
    measurements = evaluate_vectors(rows, ROOT / 'tests/data/de440-test.bsp')
    assert len(measurements) == 1710
    assert not any(failed(item) for item in measurements)


@pytest.mark.skipif(not os.environ.get('NIRAYANA_DE440'), reason='full DE440 not configured')
def test_jpl_full_range_apparent_vectors():
    rows = load_vectors([ROOT / 'tests/vectors/positions-horizons-full.jsonl'])
    assert len(rows) == 380
    measurements = evaluate_vectors(rows, Path(os.environ['NIRAYANA_DE440']))
    assert not any(failed(item) for item in measurements)


def test_jpl_solar_origin_closure():
    rows = load_vectors([ROOT / 'tests/vectors/m3-heliocentric-horizons.jsonl'])
    full = os.environ.get('NIRAYANA_DE440')
    if not full:
        rows = [row for row in rows if 1990 <= JulianDate(**row['input']['ut_jd']).to_calendar().year <= 2030]
    assert len(rows) == (18 if full else 6)
    items = evaluate_vectors(rows, Path(full) if full else ROOT/'tests/data/de440-test.bsp')
    assert not any(failed(item) for item in items)


@pytest.mark.parametrize('option', ['light_time', 'solar_deflection', 'aberration', 'precession_nutation'])
def test_each_correction_switch_is_public_and_effective(ephemeris, instant, option):
    apparent = ephemeris.position('mercury', instant)
    isolated = ephemeris.position('mercury', instant, **{option: False})
    assert apparent.longitude != isolated.longitude
    if option != 'light_time':
        assert apparent.distance == isolated.distance


def test_frame_bypass_and_self_origin_conventions(ephemeris, instant):
    mean = ephemeris.position('moon', instant, equinox='mean_of_date', precession_nutation=False)
    true = ephemeris.position('moon', instant, equinox='true_of_date', precession_nutation=False)
    assert mean == true
    assert astuple(ephemeris.position('sun', instant, origin='heliocentric')) == (0.0,)*6
    assert ephemeris.position('sun', instant, solar_deflection=False) == ephemeris.position('sun', instant)


def test_center_never_falls_back_to_barycenter(ephemeris, instant):
    for body in ('mercury', 'venus'):
        assert ephemeris.position(body, instant, planet_reference='center').distance > 0
    with pytest.raises(SPKPathError):
        ephemeris.position('mars', instant, planet_reference='center')


@pytest.mark.parametrize('body', ['mean_node', 'true_node'])
def test_node_geometric_and_origin_contract(ephemeris, instant, body):
    default = ephemeris.position(body, instant)
    geometric = ephemeris.position(body, instant, light_time=False, aberration=False, solar_deflection=False)
    assert default == geometric
    assert default.latitude == default.distance == default.latitude_speed == default.distance_speed == 0
    with pytest.raises(PositionError, match='geocentric'):
        ephemeris.position(body, instant, origin='heliocentric')


def test_osculating_node_lies_in_orbital_plane_and_ascends(ephemeris, instant):
    import erfa
    import numpy as np
    state = ephemeris.state(301, 399, at=instant)
    matrix = erfa.ecm06(*instant.tt.parts)
    h = np.cross(matrix @ state.position, matrix @ state.velocity)
    result = ephemeris.position('true_node', instant, equinox='mean_of_date')
    angle = math.radians(result.longitude)
    node = np.array([math.cos(angle), math.sin(angle), 0.0])
    assert abs(float(h @ node))/float(np.linalg.norm(h)) < 1e-14
    assert np.cross(h, node)[2] > 0


@pytest.mark.parametrize('name', ['lahiri', 'krishnamurti', 'raman', 'fagan_bradley', 'yukteshwar'])
def test_named_ayanamsa_requires_anchor_and_preserves_it(name):
    with pytest.raises(PositionError, match='requires explicit'):
        Ayanamsa(name)
    epoch = JulianDate(2451545, 6.0)
    definition = Ayanamsa(name, epoch, 23.0)
    assert definition.degrees(Instant(epoch, ConstantDeltaT(0))) == 23.0


def test_sidereal_output_and_optional_nutation(ephemeris, instant):
    import erfa
    mean = Ayanamsa('raman', 2451545.0, 22.0)
    true = Ayanamsa('raman', 2451545.0, 22.0, True)
    nutation = float(erfa.nut06a(*instant.tt.parts)[0])*180/math.pi
    assert true.degrees(instant)-mean.degrees(instant) == pytest.approx(nutation, abs=1e-14)
    tropical = ephemeris.position('moon', instant)
    sidereal = ephemeris.position('moon', instant, zodiac=Sidereal(mean, convention='apparent'))
    assert ((tropical.longitude-sidereal.longitude) % 360) == pytest.approx(mean.degrees(instant), abs=1e-13)
    assert tropical.latitude == sidereal.latitude and tropical.distance == sidereal.distance
    assert sidereal.longitude_speed < tropical.longitude_speed
    assert Ayanamsa('tropical').degrees(instant) == 0


def test_speed_step_convergence_and_station_signs(ephemeris):
    samples = [Instant(2451545.0+day, ConstantDeltaT(64)) for day in range(0, 366, 5)]
    positions = [ephemeris.position('mercury', value) for value in samples]
    assert any(value.longitude_speed < 0 for value in positions)
    assert any(value.longitude_speed > 0 for value in positions)
    pairs = [(a, b) for a, b, x, y in zip(samples, samples[1:], positions, positions[1:])
             if x.longitude_speed*y.longitude_speed < 0]
    assert pairs
    low, high = pairs[0]
    left_sign = ephemeris.position('mercury', low).longitude_speed
    for _ in range(22):
        middle = Instant((low.ut.value+high.ut.value)/2, ConstantDeltaT(64))
        rate = ephemeris.position('mercury', middle).longitude_speed
        if left_sign*rate > 0:
            low = middle
        else:
            high = middle
    rates = [ephemeris.position('mercury', middle, speed_step_seconds=step).longitude_speed for step in (30, 60, 120)]
    assert max(abs(rate) for rate in rates) < 1e-5
    assert max(rates)-min(rates) < 1e-6
    for body in ('moon', 'mars', 'true_node'):
        rates = [ephemeris.position(body, samples[12], speed_step_seconds=step).longitude_speed for step in (30, 60, 120)]
        assert max(rates)-min(rates) < 1e-5


def test_shared_ephemeris_is_reentrant(ephemeris):
    instants = [Instant(2451545.0+day, ConstantDeltaT(64)) for day in range(12)]
    expected = [ephemeris.position('moon', value) for value in instants]
    with ThreadPoolExecutor(max_workers=4) as pool:
        actual = list(pool.map(lambda value: ephemeris.position('moon', value), instants))
    assert actual == expected


@pytest.mark.parametrize('option,value', [('frame','other'), ('origin','other'), ('equinox','other'),
    ('planet_reference','other'), ('light_time',1), ('speed_step_seconds',0), ('speed_step_seconds',math.inf),
    ('speed_step_seconds',1e-300), ('light_time_tolerance_seconds',math.nan), ('light_time_max_iterations',0), ('deflection_limiter',-1)])
def test_bad_options_fail(ephemeris, instant, option, value):
    with pytest.raises(PositionError):
        ephemeris.position('moon', instant, **{option: value})


def test_nonconvergence_is_explicit(ephemeris, instant):
    with pytest.raises(PositionError, match='converge'):
        ephemeris.position('pluto', instant, light_time_max_iterations=1)


def test_ayanamsa_vector_honors_constant_model(monkeypatch):
    monkeypatch.setattr(DefaultDeltaT, 'seconds', lambda *args: pytest.fail('constant model must be used'))
    vector = {'id':'anchor-control', 'fn':'ayanamsa',
              'input': {'ut_jd': {'day_number':2451545, 'hour':0.0}, 'name':'lahiri',
                        'epoch_jd': {'day_number':2451545, 'hour':0.02}, 'epoch_degrees':23.0},
              'expect': {'degrees':383.0},
              'conventions': {'delta_t_model': {'kind':'constant','seconds':72}, 'include_nutation':False}}
    assert evaluate_ayanamsa(vector).error == 0
    assert len(evaluate_vectors([vector], Path('absent.bsp'))) == 1


def test_parity_is_descriptive_and_counts_chart_boundaries():
    from validate_vectors import Measurement
    values = [Measurement('position', 'deg (longitude)', 'parity', 0.01, 1e-5,
                          validation_set='parity', boundary_changes=(True, True, False, True)),
              Measurement('position', 'deg (longitude)', 'truth', 0.01, 1e-5)]
    assert not failed(values[0]) and failed(values[1])
    report = markdown_report(values)
    assert 'Validation set: truth' in report and 'Validation set: parity' in report
    assert '| 1 | 1 | 0 | 1 |' in report
    assert 'P50' in report and 'P90' in report


def test_parity_real_runner_does_not_fail_on_analytic_deviation():
    row = load_vectors([ROOT / 'tests/vectors/positions-horizons.jsonl'])[0]
    # Deliberate perturbation is a rejection/control test, not a scientific key.
    row['expect']['longitude'] += 0.01
    row['validation_set'] = 'parity'
    values = evaluate_vectors([row], ROOT / 'tests/data/de440-test.bsp')
    assert not any(failed(item) for item in values)
    assert any(item.error > item.tolerance for item in values)
    row['validation_set'] = 'reference_jpl'
    assert any(failed(item) for item in evaluate_vectors([row], ROOT / 'tests/data/de440-test.bsp'))


def test_sidereal_heliocentric_sun_obeys_same_subtraction(ephemeris, instant):
    definition = Ayanamsa('lahiri', 2451545.0, 23.0)
    result = ephemeris.position('sun', instant, origin='heliocentric', zodiac=Sidereal(definition))
    assert result.longitude == (-definition.degrees(instant)) % 360
    assert result.longitude_speed < 0 and result.distance == 0


def test_parity_boundary_counts_come_from_actual_circular_longitudes():
    from types import SimpleNamespace
    from validate_vectors import evaluate_position
    ephemeris = SimpleNamespace(position=lambda *args, **kwargs: SimpleNamespace(longitude=0.001))
    row = {'id':'boundary-control','fn':'position', 'input':{'body':'moon','ut_jd':2451545.0},
           'expect':{'longitude':359.999}, 'conventions':{'delta_t_model':{'kind':'constant','seconds':64}}}
    result = evaluate_position(ephemeris, row)[0]
    assert result.error == pytest.approx(0.002, abs=1e-12)
    assert result.boundary_changes == (True, True, True, True)


@pytest.mark.parametrize('year', [1850, 1900, 2000, 2100, 2145])
def test_mean_node_published_argument_and_nutation(ephemeris, year):
    import erfa
    from nirayana import CalendarDate
    epoch = Instant(CalendarDate(year, 1, 1).to_julian_date(), ConstantDeltaT(64))
    first, second = epoch.tt.parts
    centuries = ((first - 2451545.0) + second) / 36525.0
    expected = math.degrees(float(erfa.faom03(centuries))) % 360.0
    if year < 1990 or year >= 2030:
        import os
        from nirayana import SPKCoverageError
        full = os.environ.get('NIRAYANA_DE440')
        if full:
            ephemeris = Ephemeris(full)
        else:
            with pytest.raises(SPKCoverageError):
                ephemeris.position('mean_node', epoch)
            return
    mean = ephemeris.position('mean_node', epoch, equinox='mean_of_date')
    true = ephemeris.position('mean_node', epoch)
    assert abs((mean.longitude-expected+180) % 360-180) < 1e-12
    dpsi = math.degrees(float(erfa.nut06a(first, second)[0]))
    assert abs((true.longitude-mean.longitude-dpsi+180) % 360-180) < 1e-12
    assert (true.distance, true.distance_speed) == (0, 0)


@pytest.mark.parametrize('options', [{}, {'origin': 'heliocentric'}, {'frame': 'equatorial'},
    {'equinox': 'mean_of_date'}, {'light_time': False}, {'solar_deflection': False},
    {'aberration': False}, {'precession_nutation': False}, {'speed_step_seconds': 3600}])
def test_batch_and_series_equal_scalar(ephemeris, instant, options):
    bodies = ['sun', 'moon', 'mercury', 'venus', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto']
    if options.get('origin') != 'heliocentric':
        bodies += ['mean_node', 'true_node']
    bodies += ['moon']
    zodiac = Sidereal(Ayanamsa('lahiri', 2451545.0, 23.0, True))
    expected = [ephemeris.position(body, instant, zodiac=zodiac, **options) for body in bodies]
    assert ephemeris.positions(iter(bodies), instant, zodiac=zodiac, **options) == expected
    epochs = [instant, Instant(2451544.9, ConstantDeltaT(0)), instant, Instant(2451545.1, ConstantDeltaT(-1))]
    assert ephemeris.position_series('mercury', iter(epochs), zodiac=zodiac, **options) == [
        ephemeris.position('mercury', epoch, zodiac=zodiac, **options) for epoch in epochs]


def test_batch_reuses_frames_and_observer_states(ephemeris, instant, monkeypatch):
    from collections import Counter
    import importlib
    module = importlib.import_module('nirayana.positions')
    from nirayana.spk import SPK
    counts = Counter()
    original_frame, original_state = module.orientation, SPK.state

    def frame(*args, **kwargs):
        counts['frame'] += 1
        return original_frame(*args, **kwargs)

    def state(self, target, center, time):
        counts[target, center] += 1
        return original_state(self, target, center, time)

    monkeypatch.setattr(module, 'orientation', frame)
    monkeypatch.setattr(SPK, 'state', state)
    bodies = ['moon', 'mercury', 'venus', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto']
    ephemeris.positions(bodies, instant)
    assert counts['frame'] == counts[399, 0] == counts[10, 0] == 3
    counts.clear()
    ephemeris.positions(['mean_node', 'mean_node'], instant)
    assert counts == {'frame': 6}
    counts.clear()
    ephemeris.positions(bodies, instant, origin='heliocentric')
    assert counts[10, 0] == 3
    assert counts[399, 0] == 0


def test_batch_empty_errors_and_concurrent_reentrance(ephemeris, instant):
    assert ephemeris.positions([], instant) == []
    assert ephemeris.position_series('moon', []) == []
    with pytest.raises(PositionError):
        ephemeris.position_series('invalid', [])
    with pytest.raises(PositionError):
        ephemeris.positions(['moon', 'mean_node'], instant, origin='heliocentric')
    with pytest.raises(PositionError):
        ephemeris.positions([], instant, speed_step_seconds=0)
    with pytest.raises(PositionError):
        ephemeris.position_series('moon', [instant, None])
    epochs = [instant, Instant(2451546, ConstantDeltaT(0))] * 8
    bodies = ['moon', 'mean_node', 'mars']
    expected = [ephemeris.positions(bodies, epoch) for epoch in epochs]
    with ThreadPoolExecutor(max_workers=4) as pool:
        actual = list(pool.map(lambda epoch: ephemeris.positions(bodies, epoch), epochs))
    assert actual == expected


def test_reference_rate_override_preserves_truth_and_angle_failures():
    from copy import deepcopy
    row = load_vectors([ROOT / 'tests/vectors/positions-horizons.jsonl'])[0]
    # Perturb a recorded JPL key only to test acceptance policy, not astronomy.
    row['expect']['longitude_speed'] += 1
    reference = deepcopy(row)
    reference['validation_set'] = 'reference_jpl'
    path = ROOT / 'tests/data/de440-test.bsp'
    assert any(failed(item) for item in evaluate_vectors([reference], path))
    items = evaluate_vectors([reference], path, reference_rates_informational=True)
    assert not any(failed(item) for item in items)
    report = markdown_report(items)
    assert 'Informational reference rates' in report
    assert 'truth-set rate checks remain enforced' in report
    assert any(failed(item) for item in evaluate_vectors([row], path, reference_rates_informational=True))
    reference['expect']['longitude'] += 1
    assert any(failed(item) for item in evaluate_vectors([reference], path, reference_rates_informational=True))
    reference['expect']['longitude_speed'] = float('nan')
    with pytest.raises(ValueError, match='finite'):
        evaluate_vectors([reference], path, reference_rates_informational=True)
    with pytest.raises(ValueError, match='unsupported vector function'):
        evaluate_vectors([dict(row, fn='unsupported')], path, reference_rates_informational=True)


def test_mean_node_default_bound_and_explicit_override(ephemeris, instant):
    row = dict(id='node-bound-policy', fn='position', input=dict(body='mean_node', ut_jd=2451545.0),
               expect=dict(longitude=ephemeris.position('mean_node', instant).longitude + 0.31/3600),
               conventions=dict(delta_t_model=dict(kind='constant', seconds=64)))
    path = ROOT / 'tests/data/de440-test.bsp'
    item, = evaluate_vectors([row], path)
    assert item.tolerance == 0.5/3600 and not failed(item)
    row['conventions']['absolute_tolerances'] = dict(longitude=0.1/3600)
    item, = evaluate_vectors([row], path)
    assert failed(item)


@pytest.mark.skip(reason="comparison vectors are held outside this release")
def test_fitted_ayanamsas_match_all_supplied_anchors_and_keys(ephemeris):
    from dataclasses import FrozenInstanceError
    from validate_vectors import vector_instant
    rows = load_vectors([ROOT / 'tests/vectors/m2-ayanamsa-reference.jsonl'], default_validation_set='reference_jpl')
    assert len(rows) == 230
    anchors = {}
    errors = []
    for row in rows:
        inputs = row['input']
        definition = Ayanamsa(inputs['name'], anchor_mode='reference_j2000')
        assert definition.provenance == 'fitted to a reference implementation at J2000, not published'
        assert definition.epoch_degrees.hex() == inputs['epoch_degrees'].hex()
        assert definition.epoch_jd.value == inputs['epoch_jd'] == 2451545.0
        anchors.setdefault(inputs['name'], set()).add(definition.epoch_degrees)
        instant = vector_instant(row)
        value = definition.degrees(instant)
        explicit = Ayanamsa(inputs['name'], inputs['epoch_jd'], inputs['epoch_degrees'])
        assert value == explicit.degrees(instant)
        assert value == ephemeris.ayanamsa(inputs['name'], instant, anchor_mode='reference_j2000')
        error = abs((value-row['expect']['degrees']+180) % 360-180)*3600
        errors.append(error)
        assert error <= row['conventions']['absolute_tolerance_arcsec']
        # Exercise the runner with mode selection instead of an explicit pair.
        adapted = dict(row, input={key: value for key, value in inputs.items() if key not in ('epoch_jd', 'epoch_degrees')})
        adapted['input']['anchor_mode'] = 'reference_j2000'
        assert evaluate_ayanamsa(adapted).error == evaluate_ayanamsa(row).error
        nutated = Ayanamsa(inputs['name'], include_nutation=True, anchor_mode='reference_j2000')
        assert nutated.degrees(instant) == Ayanamsa(inputs['name'], inputs['epoch_jd'], inputs['epoch_degrees'], True).degrees(instant)
    assert len(anchors) == 5 and all(len(values) == 1 for values in anchors.values())
    assert max(errors) < 0.00101
    epoch = Instant(2451545.0, ConstantDeltaT(0))
    assert definition.degrees(epoch) == definition.epoch_degrees
    with pytest.raises(FrozenInstanceError):
        definition.anchor_mode = 'explicit'


def test_fitted_mode_rejects_ambiguous_definitions_and_routes_sidereal(ephemeris, instant):
    for fields in ({'epoch_jd': 2451545.0}, {'epoch_degrees': 23.0},
                   {'epoch_jd': 2451545.0, 'epoch_degrees': 23.0}):
        with pytest.raises(PositionError, match='no explicit anchor'):
            Ayanamsa('lahiri', anchor_mode='reference_j2000', **fields)
    with pytest.raises(PositionError):
        Ayanamsa('tropical', anchor_mode='reference_j2000')
    with pytest.raises(PositionError):
        Ayanamsa('lahiri', anchor_mode='unknown')
    with pytest.raises(PositionError):
        Ayanamsa('lahiri')
    definition = Ayanamsa('lahiri', anchor_mode='reference_j2000')
    zodiac = dict(kind='sidereal', ayanamsa='lahiri', anchor_mode='reference_j2000')
    value = ephemeris.position('moon', instant, zodiac=zodiac)
    assert value == ephemeris.position('moon', instant, zodiac=Sidereal(definition))
    row = dict(id='compatibility-zodiac-routing', fn='position',
               input=dict(body='moon', ut_jd=2451545.0, zodiac=zodiac),
               expect=dict(longitude=value.longitude), conventions=dict(delta_t_model=dict(kind='constant', seconds=64)))
    assert not any(failed(item) for item in evaluate_vectors([row], ROOT / 'tests/data/de440-test.bsp'))


def test_untagged_vector_set_selection_preserves_explicit_identity(tmp_path):
    import json
    path = tmp_path / 'sets.jsonl'
    path.write_text('\n'.join(json.dumps(row) for row in ({'id': 'untagged'}, {'id': 'tagged', 'validation_set': 'truth'})))
    before = path.read_bytes()
    rows = load_vectors([path], default_validation_set='parity')
    assert [row['validation_set'] for row in rows] == ['parity', 'truth']
    assert path.read_bytes() == before
    assert 'validation_set' not in load_vectors([path])[0]
    with pytest.raises(ValueError):
        load_vectors([path], default_validation_set='unknown')
    path.write_text('[]\n')
    with pytest.raises(ValueError, match='object'):
        load_vectors([path], default_validation_set='reference_jpl')


@pytest.mark.skip(reason="comparison vectors are held outside this release")
def test_external_vector_file_integrity():
    import hashlib
    expected = {
        'm2-ayanamsa-reference.jsonl': 'ef0c950a0112258af088d1c93a4aa6d7d2b3e431fa76fb1950f12fcd95546e62',
        'm2-positions-reference.jsonl': '2b61863dabc462a4169a0b5c2886bd827d921a8722ea16c8960b51c39be6dbd0',
        'm2-positions-parity.jsonl': 'c298461351de75921ed663cf7a4782612d9417e943c423a9f1e106aa0a24a635',
        'm2-pipeline-reference.jsonl': '75382d3c984cd985bcb065057e505a88a498bac3c3960ff1c323ba6066933947',
    }
    for name, digest in expected.items():
        assert hashlib.sha256((ROOT / 'tests/vectors' / name).read_bytes()).hexdigest() == digest
