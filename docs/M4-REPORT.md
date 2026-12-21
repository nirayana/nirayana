# Initial M4 — Sun/Moon rise and set, with explicit coverage

**Historical baseline:** the [M4 follow-up](M4-FOLLOWUP.md) supersedes the angle
coverage policy and performance figures below, and adds the supplied external
keys and explicit event tolerance overrides.

Adds topocentric event searches and a daily rise/set batch. For example, a
window containing only Moonset now returns `no_event(opposite_event_only)`
for Moonrise, rather than a misleading circumpolar result. A tangency returns
`no_event(tangency)`. Always-above/below requires no crossing of either kind.
The first requested crossing in `(start,end]` is returned, within documented
numerical boundary resolution. Sun/Moon parallax and diurnal aberration are
included. All atmosphere, limb, horizon, elevation and search choices are
explicit. Invalid input and incomplete kernel coverage raise typed errors.

This branch starts at accepted M3 head
`89047165225aa7b3fecbac395447e3164121dddf`. The requested base is `main`, so its
PR includes the accepted predecessor history until the maintainer merges it.
M5 is not started. Historical ayanamsa definitions and M2 series throughput
remain the previously recorded open work for later milestones.

## Accuracy and independent evidence

192 JPL-derived event keys pass in Swift and Python. Horizons quantity 4
supplies airless topocentric altitude, quantity 20 range, and quantities 30/49
the time-scale offsets. The expected event is derived from JPL samples plus
the declared published limb/refraction equations. Nirayana's result only
chooses the query bracket; it is never copied as the expected value. Five-point
and three-point root interpolation differ by at most 5.59e-7 s. Exact queries,
responses and hashes are committed. This validates those declared atmospheric
formulas against independent geometry, not refraction against measured weather.

The JPL source is DE441 with its Earth-site orientation; Nirayana uses DE440
and IAU 2006/2000A without polar motion. No fit to these residuals was made.
The larger high-latitude residuals remain below the requested two-arcsecond
bound; the comparison does not isolate each model difference.

| Body | Latitude band | Event rows (rise/set) | Maximum error | Tolerance | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| Sun | abs(latitude)<60° | 54 (27/27) | 0.029023 s | 2 s | 0 |
| Moon | abs(latitude)<60° | 54 (27/27) | 0.030449 s | 2 s | 0 |
| Sun | abs(latitude)>=60° | 48 (24/24) | 0.347306 arcsec | 2 arcsec | 0 |
| Moon | abs(latitude)>=60° | 36 (18/18) | 0.338717 arcsec | 2 arcsec | 0 |
| Both | All sampled bands | 192 | 0 event-status mismatches | Exact | 0 |

The detailed count/maximum/P99 tables are in [VALIDATION-EVENTS.md](VALIDATION-EVENTS.md).
High-latitude error is the defining altitude residual at the expected time;
status is still checked separately. The keys span equinox/solstices, both
hemispheres to ±80°, sea level and 2000 m, center/upper limb, no/constant/Bennett
refraction, pressure, temperature, horizon and dip choices.

Polar day/night, missing Moonrise, a constructed true tangency, a short pair
of crossings inside one hourly grid cell, exact window boundaries and
out-of-coverage windows have separate structural tests in both languages.
Those tests sample actual altitudes and compare finer scans; they are not
presented as independent reference keys. There are no validation-team M4 keys
in this milestone yet.

Official USNO one-day records cover Singapore, Greenwich, New York, Sydney,
Tromsø and Ushuaia on 2025-03-20, 2025-06-21 and 2025-12-21 (18 queries).
The 62 published rise/set times agree within about half a minute. A fixed
34-arcminute correction is used for this comparison. USNO uses a nominal
fixed solar horizon while this comparison retains the variable solar angular
radius and topocentric parallax; minute rounding and these convention differences
make the USNO records coarse checks, not two-second precision keys. The test
uses an explicitly separate 40 s diagnostic bound (30 s rounding plus 10 s
allowance for these model conventions).

| Source/body | Event times | Maximum absolute time difference |
| --- | ---: | ---: |
| USNO sun | 32 | 30.053177 s |
| USNO moon | 30 | 29.647464 s |

## Parallel algorithms and performance

Local full-data Python suite: **239 passed**. Swift: **43 passed**.
M4 language comparison: **336 rows, 1268 numeric values**, maximum relative
difference **1.06070e-15**, no failures at 1e-12. This includes 260 events,
36 always-above, 36 always-below, and four opposite-event-only results;
tangency is additionally exercised directly in both test suites.
M2 regression parity retains 8064 exact values plus 460 exact fitted-anchor
comparisons. M3 retains 5808 cases with maximum relative difference 1.41028e-16.
Clean-room/name/header/size checks pass. CI uses only the committed CI kernel.

Single-thread release build on macOS 27.0 arm64, Apple Swift 6.3.3. Daily batch
at latitude 45°, longitude 0°, for 365 consecutive UT1 days starting 2025-01-01;
default ΔT and event options. Kernel opening is outside the measured interval;
Instant construction, both event searches and all output allocation are inside.
Each day shares one scan/extremum search between rise and set. No interpolation
between days, mutable global cache or parallelism is used.

| Body | Days | Events | Seconds | Days/s |
| --- | ---: | ---: | ---: | ---: |
| sun | 365 | 730 | 4.455286 | 81.925 |
| moon | 365 | 705 | 4.543402 | 80.336 |

This is roughly 4.5 seconds per annual Sun batch on the measured machine.
No M4 throughput threshold was specified. Further performance work remains
for M6; the existing 100,000 positions/s M2 target is not claimed as met.

## Native coverage and bundle sizes

| Kernel | Start TDB (Gregorian, 00:00) | End TDB (Gregorian, 00:00) | Bytes |
| --- | --- | --- | ---: |
| DE440s | 1849-12-26 (JD 2396752.5) | 2150-01-22 (JD 2506352.5) | 32,726,016 |
| DE440 | 1549-12-31 (JD 2287184.5) | 2650-01-25 (JD 2688976.5) | 119,799,808 |
| DE440 subset | 1800-01-01 (JD 2378496.5) | 2200-01-01 (JD 2524593.5) | 43,544,576 |
| CI subset | 1990-01-01 (JD 2447892.5) | 2030-01-01 (JD 2462502.5) | 4,360,192 |

All 14 targets are retained in the lossless 1800–2200 subset. The actual
kernel audit and hashes are in [M4-COVERAGE.md](M4-COVERAGE.md). Large files
remain outside the repository; only the 4,360,192-byte CI kernel is committed.
Coverage is the intersection of each target's interval union, preserving gaps.
Full requested event windows and internal derivative/light-time samples must
fit; native endpoints alone do not guarantee an apparent/rate result.
Positions, analytic nodes, Cartesian states, Ephemeris angles and events all
raise a typed coverage error with the supported dates. Kernel-free angle
helpers enforce the full DE440 support envelope. There is **no analytic fallback**.

## Measured convention costs


Baseline: 2026 March/June/December 21, longitude 0°, constant ΔT 69 s, upper limb, Bennett, 1010 hPa, 10 °C, zero horizon, sea level, no dip. Each choice changes only the named setting. Dip and standard-atmosphere rows compare against the 2000 m no-dip baseline. Positive March-rise shifts mean later. These are model sensitivities, not accuracy keys.

| Body | Choice | March rise shift at 0° / 45° / 60° (s) | Largest absolute rise/set shift over three dates at 0° / 45° / 60° (s) |
| --- | --- | --- | --- |
| sun | Disc center | +64.187 / +90.689 / +128.188 | 70.877 / 110.130 / 218.217 |
| sun | No refraction | +137.883 / +194.806 / +275.333 | 150.365 / 237.830 / 472.853 |
| sun | Constant 34 arcmin refraction | +1.910 / +2.698 / +3.814 | 2.083 / 3.308 / 6.687 |
| sun | Pressure 900 hPa | +15.017 / +21.218 / +29.993 | 16.376 / 26.002 / 52.473 |
| sun | Temperature 0 C | -5.051 / -7.136 / -10.088 | 5.508 / 8.751 / 17.705 |
| sun | Temperature 20 C | +4.706 / +6.649 / +9.399 | 5.132 / 8.151 / 16.471 |
| sun | Horizon +1 degree | +280.539 / +396.333 / +560.113 | 305.932 / 481.797 / 942.821 |
| sun | Elevation 2000 m, no dip | +0.000 / +0.000 / +0.000 | 0.000 / 0.000 / 0.001 |
| sun | Add dip at 2000 m | -405.593 / -573.344 / -811.167 | 442.342 / 712.125 / 1530.185 |
| sun | Standard-atmosphere pressure at 2000 m | +29.358 / +41.481 / +58.634 | 32.016 / 50.810 / 102.353 |
| sun | Scan step 60 seconds | +0.000 / +0.000 / -0.000 | 0.000 / 0.000 / 0.000 |
| sun | Derivative step 1 second | +0.000 / -0.000 / +0.000 | 0.000 / 0.000 / 0.000 |
| moon | Disc center | +69.961 / +100.604 / +151.614 | 75.048 / 115.816 / 217.156 |
| moon | No refraction | +148.450 / +213.280 / +320.870 | 157.552 / 243.221 / 454.422 |
| moon | Constant 34 arcmin refraction | +2.056 / +2.960 / +4.469 | 2.182 / 3.382 / 6.399 |
| moon | Pressure 900 hPa | +16.168 / +23.271 / +35.120 | 17.160 / 26.584 / 50.238 |
| moon | Temperature 0 C | -5.438 / -7.829 / -11.822 | 5.771 / 8.946 / 16.939 |
| moon | Temperature 20 C | +5.067 / +7.294 / +11.010 | 5.377 / 8.333 / 15.764 |
| moon | Horizon +1 degree | +302.028 / +433.037 / +649.230 | 320.551 / 492.871 / 909.620 |
| moon | Elevation 2000 m, no dip | +0.081 / +0.116 / +0.175 | 0.086 / 0.134 / 0.252 |
| moon | Add dip at 2000 m | -436.738 / -632.704 / -966.202 | 463.520 / 727.308 / 1439.782 |
| moon | Standard-atmosphere pressure at 2000 m | +31.609 / +45.485 / +68.619 | 33.547 / 51.949 / 98.036 |
| moon | Scan step 60 seconds | +0.000 / +0.000 / +0.000 | 0.000 / 0.000 / 0.000 |
| moon | Derivative step 1 second | -0.000 / -0.000 / -0.000 | 0.000 / 0.000 / 0.000 |

12 comparisons have no event; these are omitted from numeric maxima, not treated as zero.
- ('moon', 0, 6, 'set', 'Add dip at 2000 m', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Constant 34 arcmin refraction', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Derivative step 1 second', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Disc center', 'no_event', 'event')
- ('moon', 0, 6, 'set', 'Elevation 2000 m, no dip', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Horizon +1 degree', 'no_event', 'event')
- ('moon', 0, 6, 'set', 'No refraction', 'no_event', 'event')
- ('moon', 0, 6, 'set', 'Pressure 900 hPa', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Scan step 60 seconds', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Standard-atmosphere pressure at 2000 m', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Temperature 0 C', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Temperature 20 C', 'no_event', 'no_event')

## Open conventions and limits

- Default upper limb, Bennett, 1010 hPa, 10°C, horizon 0°, sea level, no dip.
  The app should select these explicitly. Fixed pressure zero is vacuum;
  an elevation-pressure estimate requires an explicit model choice.
- Bennett is evaluated at the apparent limb horizon. Below −1° its argument
  is clamped; this is a stable numerical continuation, not a physical claim
  for unusual atmospheric layers. Constant refraction is a literal correction.
- Radius, ellipsoid, rotation and dip parameters are explicit. Terrain,
  lunar mountains, polar motion and deflection of the vertical are not modeled.
- Grazing tolerance is 1e-9 degrees, time tolerance 1e-6 s by default; sub-tolerance
  excursions are treated as tangencies. The Sun/Moon extrema search is checked
  against fine scans, not offered as a generic oscillatory-function solver.
- Windows and batches are UT1 intervals, not local civil-day/time-zone conversions.
  Scalar searches retain the starting Instant's ΔT unless a model is passed;
  a date-range batch evaluates its supplied/default model daily.
- The reference conflates “no event found” and “circumpolar”. Nirayana explicitly
  keeps these separate, including `opposite_event_only` and `tangency` reasons.

Equations, parameter bounds and API details: [RISE-SET.md](RISE-SET.md).
Provenance: [PROVENANCE.md](PROVENANCE.md). Contract: [VECTORS.md](VECTORS.md).

## Reproduction

```sh
python tools/validate_vectors.py --vectors tests/vectors/events-horizons.jsonl --report docs/VALIDATION-EVENTS.md
python tools/usno_events.py
python tools/event_options.py
swift build -c release --scratch-path "$TMPDIR/nirayana-build"
python bench/m4.py --probe "$TMPDIR/nirayana-build/release/NirayanaProbe" --benchmark
python -m pytest python/tests
swift test --scratch-path "$TMPDIR/nirayana-build"
python tools/check_clean.py
```

Official sources: [JPL Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html),
[USNO API](https://aa.usno.navy.mil/data/api),
[USNO horizon definitions](https://aa.usno.navy.mil/faq/RST_defs).

CI runs Python 3.10/3.13, macOS Swift with cross-language parity, and Linux Swift. Final check links are recorded in the milestone pull request.
