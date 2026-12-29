# Optional Skyfield cross-engine experiment

This is a separate, reproducible check of **implementation agreement with the same JPL DE440s input**, not a new accuracy bound or an independent astronomical data source. It does not change the historical comparison corpus, its release gate, package requirements or the 1.2.0 release.

## Reproduce

Run from a source checkout with Python 3.12. The reference run used Python 3.12.16 on Linux x86-64 (glibc 2.41).

```sh
python3.12 -m venv /tmp/nirayana-skyfield-check
. /tmp/nirayana-skyfield-check/bin/activate
python -m pip install nirayana==1.2.0 skyfield==1.53 jplephem==2.24 \
  numpy==2.6.0 pyerfa==2.0.1.5 sgp4==2.27 certifi==2026.11.20
curl -fL https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp \
  -o /tmp/de440s.bsp
python tools/compare_skyfield.py /tmp/de440s.bsp
deactivate
```

The script requires the exact versions above and checks the kernel SHA-256
(`c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`).
The 32,726,016-byte DE440s kernel has 14 segments spanning TDB JD
2396752.5–2506352.5 (1849-12-25 through 2150-01-21); this experiment only
samples the interior. Neither the kernel nor the optional packages are
distributed here. PyPI's published Nirayana wheel is used rather than the
source checkout. No server or account is required.

## Fixed inputs and matched conventions

- Six Gregorian dates: 1900-01-01, 1950-07-01, 2000-01-01, 2026-12-27,
  2100-07-01 and 2140-01-01, all at 12:00 UT1. Set TT−UT1 to a constant
  69 s solely to isolate the comparison from Earth-rotation model
  differences. Nirayana computes split TDB, then Skyfield receives those
  identical split values; this does not independently validate time-scale
  conversion. Skyfield uses its built-in timescale tables.
- Ten targets: Sun (10), Moon (301), Mercury (1), Venus (2), Mars (4),
  Jupiter (5), Saturn (6), Uranus (7), Neptune (8), Pluto (9). Planet
  barycenters, not planet centers, are used deliberately in both engines.
  Earth's center (399), not its barycenter, is the observer.
- Compare simultaneous geocentric Cartesian states in the kernel's
  J2000/ICRS-aligned axes, position in km and velocity in km/s, using
  Nirayana's public `state` and Skyfield's vector subtraction.
- Separately compare geocentric astrometric directions in fixed ICRS axes:
  light time on, aberration, solar deflection and precession/nutation off.
  Nirayana's tropical (zero offset) equatorial `position` is compared with
  Skyfield's `observe(...).radec()` (not `apparent()`). Both report range
  converted to km with the IAU astronomical unit, 149,597,870.7 km.
- Position/velocity residuals are Euclidean norms. Right ascension is
  converted from hours to degrees and wrapped into [−180°, 180°) before
  taking the absolute difference; declination is absolute angular
  difference. No cos(declination) weighting is applied: these are coordinate
  residuals, not angular separation. The script prints all 60 rows and
  identifies the row of each observed maximum.

## Observed results

| Residual | Largest observed (60 rows) | Date / target |
| --- | ---: | --- |
| Geometric position | 1.30323753202e-5 km | 1900-01-01 Mars |
| Geometric velocity | 8.15810826403e-12 km/s | 1900-01-01 Mercury |
| Astrometric right ascension | 3.82332245863e-6 arcsec | 2140-01-01 Moon |
| Astrometric declination | 9.64003277204e-7 arcsec | 2140-01-01 Moon |
| Astrometric range | 1.32918357849e-5 km | 2140-01-01 Venus |

These are observed differences, not tolerances or confidence limits.
Floating-point implementations and platforms may differ in the last digits.
The test exercises two separately implemented kernel readers and geometric/
light-time-only position calculations across a limited set of sample epochs.
Both engines use the same coefficients; common errors are possible. This
does not test absolute astronomical accuracy, apparent positions, sidereal
longitudes or fitted ayanamsa definitions, chart boundaries, nodes, time
conversion, eclipse/rise/set predictions, or all dates. Published
[primary-source validation](ACCURACY.md) remains separate.

## References and provenance

Original MIT comparison driver; no third-party source copied. Public API
references: [Nirayana guide](GUIDE.md), [Skyfield planets](https://rhodesmill.org/skyfield/planets.html),
[Skyfield positions](https://rhodesmill.org/skyfield/positions.html) and
[Skyfield API](https://rhodesmill.org/skyfield/api.html). Skyfield 1.53 and
[jplephem 2.24](https://pypi.org/project/jplephem/2.24/) are MIT; NumPy 2.6.0
is BSD-3-Clause with bundled permissive components; pyerfa 2.0.1.5 is
BSD-3-Clause. Skyfield's transitive sgp4 2.27 (MIT) and certifi 2026.11.20
(MPL-2.0 certificate bundle) are installed only for the isolated experiment;
neither is called by the comparison driver. No third-party code is vendored.
The common kernel is the [NAIF DE440s file](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp),
also documented in [data files](KERNELS.md).
