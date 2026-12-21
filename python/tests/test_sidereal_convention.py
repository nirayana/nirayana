# SPDX-License-Identifier: MIT
"""Maintainer numeric keys and explicit sidereal frame selection."""
import hashlib
import math
import os
from pathlib import Path
import sys
import erfa
import pytest
from nirayana import Ayanamsa, ConstantDeltaT, Ephemeris, Instant, Sidereal, PositionError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from validate_vectors import evaluate_vectors, failed, load_vectors, vector_instant


@pytest.mark.skip(reason="comparison vectors are held outside this release")
def test_external_m3_keys_and_longitude_convention():
    hashes = {'m3-angles-reference.jsonl': '66c231ed811fb96be98a43580000e0368a691a3d17715659a50bdedf9a979e08',
        'm3-sidereal-positions-reference.jsonl': 'cb0fe28ea5f0b70fdac402417fe2f647f1d09121a073c31eb13cde6018a110dd',
        'm3-sidereal-time-reference.jsonl': '980fd7b07104846500d4771f0969ab68394def09fd09d0cfedd0b05b621f6fee'}
    paths = [ROOT/'tests/vectors'/name for name in hashes]
    for path in paths:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == hashes[path.name]
    rows = load_vectors(paths)
    assert len(rows) == 1400
    full = os.environ.get('NIRAYANA_DE440')
    if not full:
        rows = [row for row in rows if row['fn'] != 'position' or 1990 <= vector_instant(row).ut.to_calendar().year < 2030]
    for row in rows:
        row['validation_set'] = 'reference_jpl'
    items = evaluate_vectors(rows, Path(full) if full else ROOT/'tests/data/de440-test.bsp', reference_rates_informational=True)
    assert [item.identifier for item in items if failed(item)] == ['angles-error-longitude']
    row = next(row for row in rows if row['id'] == 'angles-error-longitude')
    assert row['input']['longitude'] == 400 and row['expect'] == {'error': 'invalid_input'}
    epoch = vector_instant(row)
    assert epoch.angles(latitude=45, longitude=400) == epoch.angles(latitude=45, longitude=40)


@pytest.mark.parametrize('convention', ['mean_equinox', 'apparent'])
def test_sidereal_conventions_positions_angles_and_rates(convention):
    eph = Ephemeris(ROOT/'tests/data/de440-test.bsp')
    epochs = [Instant(2451545+i*100, ConstantDeltaT(64)) for i in range(3)]
    bodies = ['sun','moon','mercury','venus','mars','jupiter','saturn','uranus','neptune','pluto','mean_node','true_node']
    definition = Ayanamsa('lahiri', anchor_mode='reference_j2000')
    zodiac = Sidereal(definition, convention)
    for epoch in epochs:
        batch = eph.positions(bodies, epoch, zodiac=zodiac)
        for body, value in zip(bodies, batch):
            assert value == eph.position(body, epoch, zodiac=zodiac)
            source = eph.position(body, epoch, equinox='mean_of_date' if convention == 'mean_equinox' else 'true_of_date')
            assert abs((value.longitude-source.longitude+definition.degrees(epoch)+180)%360-180) < 1e-12
            assert value.latitude == source.latitude and value.distance == source.distance
            sides = [Instant(epoch.ut.adding_seconds(dt), ConstantDeltaT(64)) for dt in (-60,60)]
            left, right = [eph.position(body, t, zodiac=zodiac).longitude for t in sides]
            assert value.longitude_speed == ((right-left+180)%360-180)/(120/86400)
        for options in ({'equinox':'mean_of_date'}, {'precession_nutation':False}):
            assert eph.position('moon', epoch, zodiac=Sidereal(definition), **options) == eph.position('moon', epoch, zodiac=Sidereal(definition,'apparent'), **options)
        value = epoch.angles(latitude=-89.5, longitude=400, zodiac=zodiac)
        tropical = epoch.angles(latitude=-89.5, longitude=40)
        offset = definition.degrees(epoch)
        if convention == 'mean_equinox':
            offset += float(erfa.nut06a(*epoch.tt.parts)[0])*(180/math.pi)
        assert abs((tropical.ascendant-value.ascendant-offset+180)%360-180) < 1e-12
        assert abs((tropical.mc-value.mc-offset+180)%360-180) < 1e-12
        assert tropical.armc == value.armc
        assert value.whole_sign_cusps[0] == math.floor(value.ascendant/30)*30
    assert eph.position_series('moon', epochs, zodiac=zodiac) == [eph.position('moon', t, zodiac=zodiac) for t in epochs]
    assert eph.angle_series(epochs, latitude=85, longitude=0, zodiac=zodiac) == [t.angles(latitude=85, longitude=0, zodiac=zodiac) for t in epochs]
    with pytest.raises(PositionError):
        Sidereal(definition, 'unknown')
