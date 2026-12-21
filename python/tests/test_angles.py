# SPDX-License-Identifier: MIT
"""Horizon geometry, time-scale isolation, polar behavior and recorded JPL checks."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
import math
from pathlib import Path
import sys
import erfa
import pytest
from nirayana import (AngleError, Ayanamsa, ConstantDeltaT, Ephemeris, Instant, JulianDate,
    PolarLocationError, UndefinedAscendantError, angle_series, angles, sidereal_time)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from validate_vectors import evaluate_vectors, failed, load_vectors, markdown_report


def separation(a, b, turn=360):
    return (a-b+turn/2) % turn-turn/2


def obliquity(instant):
    return float(erfa.obl06(*instant.tt.parts) + erfa.nut06a(*instant.tt.parts)[1])


@pytest.mark.parametrize('latitude', [0, 27.15, -33.9, 45, -45, 66.56, -66.56, 80, -80, 85, -85, 89, -89])
def test_rising_horizon_and_upper_meridian_geometry(latitude):
    for year in (1850, 2000, 2145):
        for month in (3, 6, 9, 12):
            epoch = Instant.from_calendar(year, month, 21, delta_t=ConstantDeltaT(64))
            epsilon = obliquity(epoch)
            for theta in (0, 45, 90, 135, 180, 225, 270, 315):
                longitude = theta - epoch.sidereal_time()*15
                value = epoch.angles(latitude=latitude, longitude=longitude)
                longitude_radians = math.radians(value.ascendant)
                ra = math.atan2(math.sin(longitude_radians)*math.cos(epsilon), math.cos(longitude_radians))
                dec = math.asin(math.sin(longitude_radians)*math.sin(epsilon))
                hour = math.radians(value.armc)-ra
                azimuth, altitude = erfa.hd2ae(hour, dec, math.radians(latitude))
                assert abs(altitude) < 2e-14
                assert 0 < azimuth < math.pi
                # A fixed sky direction gains altitude under a small forward rotation.
                _, before = erfa.hd2ae(hour-1e-7, dec, math.radians(latitude))
                _, after = erfa.hd2ae(hour+1e-7, dec, math.radians(latitude))
                assert after > before
                mc = math.radians(value.mc)
                mc_ra = math.degrees(math.atan2(math.sin(mc)*math.cos(epsilon), math.cos(mc)))
                assert abs(separation(mc_ra, value.armc)) < 1e-12
                assert value.whole_sign_cusps[0] == 30*math.floor(value.ascendant/30)
                assert all((value.whole_sign_cusps[i]-value.whole_sign_cusps[i-1]) % 360 == 30 for i in range(1, 12))


def test_sidereal_split_time_scales_and_longitude():
    for year in (1850, 2000, 2145):
        epoch = Instant.from_calendar(year, 6, 21, 12.123456789, delta_t=ConstantDeltaT(6400))
        for kind, routine in (('mean', erfa.gmst06), ('apparent', erfa.gst06a)):
            expected = float(routine(*epoch.ut.parts, *epoch.tt.parts)) * (12/math.pi)
            assert abs(separation(epoch.sidereal_time(kind=kind), expected, 24)) < 1e-13
            assert abs(separation(epoch.sidereal_time(kind=kind, longitude=15), expected, 24)-1) < 1e-13
            assert epoch.sidereal_time(kind=kind, longitude=-78) == epoch.sidereal_time(kind=kind, longitude=282)
        shifted = Instant(epoch.ut.adding_seconds(0.033), ConstantDeltaT(6400))
        change = separation(shifted.sidereal_time(), epoch.sidereal_time(), 24)*3600
        assert abs(change-0.03309035) < 1e-6
        assert epoch.sidereal_time() != Instant(epoch.ut, ConstantDeltaT(0)).sidereal_time()


def test_poles_tangencies_and_polar_circle():
    epoch = Instant(2451545.0, ConstantDeltaT(64))
    for pole in (-90, 90):
        with pytest.raises(PolarLocationError):
            epoch.angles(latitude=pole, longitude=0)
    epsilon = obliquity(epoch)
    for sign in (-1, 1):
        latitude = sign*(90-math.degrees(epsilon))
        theta = 270 if sign > 0 else 90
        with pytest.raises(UndefinedAscendantError):
            epoch.angles(latitude=latitude, longitude=theta-epoch.sidereal_time()*15)
        latitude = sign*80
        theta = math.degrees(math.asin(-1/(math.tan(math.radians(latitude))*math.tan(epsilon)))) % 360
        longitude = theta-epoch.sidereal_time()*15
        with pytest.raises(UndefinedAscendantError):
            epoch.angles(latitude=latitude, longitude=longitude)
        left = epoch.angles(latitude=latitude, longitude=longitude-0.001)
        right = epoch.angles(latitude=latitude, longitude=longitude+0.001)
        assert abs(separation(left.ascendant, right.ascendant)) > 179.99
    longitude = 180-epoch.sidereal_time()*15
    value = epoch.angles(latitude=85, longitude=longitude)
    assert int(value.mc/30) == int(value.ascendant/30)
    assert value.whole_sign_cusps[9] != value.mc


def test_sidereal_angles_and_batches():
    epochs = [Instant(2451545+i/1440, ConstantDeltaT(64)) for i in range(121)]
    zodiac = Ayanamsa('lahiri', anchor_mode='reference_j2000')
    values = angle_series(epochs, latitude=-85, longitude=151.2, zodiac=zodiac)
    assert values == [epoch.angles(latitude=-85, longitude=151.2, zodiac=zodiac) for epoch in epochs]
    for epoch, value in zip(epochs, values):
        tropical = epoch.angles(latitude=-85, longitude=151.2)
        offset = zodiac.degrees(epoch) + float(erfa.nut06a(*epoch.tt.parts)[0])*(180/math.pi)
        assert abs(separation(tropical.ascendant-value.ascendant, offset)) < 1e-12
        assert abs(separation(tropical.mc-value.mc, offset)) < 1e-12
        assert value.armc == tropical.armc
    assert angle_series([], latitude=89, longitude=0) == []
    ephemeris = Ephemeris(ROOT / 'tests/data/de440-test.bsp')
    assert ephemeris.angle_series(epochs, latitude=-85, longitude=151.2, zodiac=zodiac) == values
    assert ephemeris.angles(epochs[0], latitude=-85, longitude=151.2, zodiac=zodiac) == values[0]
    assert ephemeris.sidereal_time(epochs[0]) == epochs[0].sidereal_time()
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda t: t.angles(latitude=-85, longitude=151.2, zodiac=zodiac), epochs)) == values
    with pytest.raises(FrozenInstanceError):
        values[0].ascendant = 0


@pytest.mark.parametrize('fields', [{'latitude': 91}, {'latitude': -91}, {'latitude': math.nan},
    {'latitude': True}, {'longitude': math.inf}, {'longitude': True}])
def test_invalid_inputs(fields):
    with pytest.raises(AngleError):
        angles(Instant(2451545.0), **({'latitude': 0, 'longitude': 0} | fields))


def test_vector_wrap_cusps_errors_and_latitude_bands():
    epoch = Instant(2451545.0, ConstantDeltaT(0))
    rows = []
    for latitude in (0, -85):
        value = epoch.angles(latitude=latitude, longitude=15)
        rows.append(dict(id=f'geometry-routing-{latitude}', fn='angles', input=dict(ut_jd=2451545.0, latitude=latitude, longitude=15),
            expect=dict(ascendant=value.ascendant+360, mc=value.mc-360, armc=value.armc, whole_sign_cusps=list(value.whole_sign_cusps)),
            conventions=dict(delta_t_model=dict(kind='constant', seconds=0))))
    rows.append(dict(id='pole', fn='angles', input=dict(ut_jd=2451545.0, latitude=90, longitude=0),
                     expect=dict(error='polar_location'), conventions={}))
    rows.append(dict(id='hours-wrap', fn='sidereal_time', input=dict(ut_jd=2451545.0, kind='apparent'),
                     expect=dict(hours=epoch.sidereal_time()+24), conventions=dict(delta_t_model=dict(kind='constant', seconds=0))))
    items = evaluate_vectors(rows, ROOT/'absent.bsp')
    assert not any(failed(item) for item in items)
    report = markdown_report(items)
    assert 'Angles nonpolar: truth' in report and 'Angles polar: truth' in report
    rows[0]['expect']['whole_sign_cusps'][0] = (rows[0]['expect']['whole_sign_cusps'][0]+30) % 360
    assert any(failed(item) for item in evaluate_vectors(rows, ROOT/'absent.bsp'))
    rows[0]['expect']['whole_sign_cusps'] = [0]*11
    with pytest.raises(ValueError, match='length 12'):
        evaluate_vectors(rows, ROOT/'absent.bsp')
    with pytest.raises(ValueError, match='unsupported vector function'):
        evaluate_vectors([dict(rows[0], fn='not_implemented')], ROOT/'absent.bsp')


def test_recorded_horizons_orientation():
    rows = load_vectors([ROOT/'tests/vectors/m3-sidereal-horizons.jsonl', ROOT/'tests/vectors/m3-angles-horizons.jsonl'])
    assert len(rows) == 648
    assert not any(failed(item) for item in evaluate_vectors(rows, ROOT/'absent.bsp'))
