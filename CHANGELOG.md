# Changelog

1.2.0 is the first public release. Earlier versions were development milestones, and their tags are not in this repository.

## 1.2.1

- Select the public Swift library for Swift Package Index compatibility checks instead of the desktop executable and benchmark targets.
- Add iOS device/simulator and macOS Xcode library scheme checks; retain the SwiftPM desktop builds and tests.
- Clarify platform support and publish reproducible, separately scoped cross-engine and sidereal-convention evidence.

Numerical algorithms, API, data and validation keys are unchanged from 1.2.0.

## 1.2.0

- Adds a pure TypeScript package in `typescript/`, for Node and browsers, with the same defaults and no runtime dependencies. See docs/TYPESCRIPT.md.
- Adds the `nirayana` command-line tool: positions, angles, rise and set, eclipses and a JPL data download. It only calls the existing Swift API, and checks the downloaded file's SHA-256 each time it reads it.
- Supports the current Python releases, 3.11 to 3.15, and the latest Node LTS releases, 22, 24 and 26. Python 3.10 no longer receives updates and is no longer supported.
- Python coverage errors give a limit outside the calendar's range in TDB seconds instead of raising `CalendarError`, as Swift does.
- `tools/fetch_de440.py` now ignores a relative `XDG_CACHE_HOME`, as the command-line tool does.
- Swift and Python results are unchanged from 1.1.2.

## 1.1.2 — prepared, not published

- Prepares the source release from the reviewed snapshot.
- Includes the public validation set. External comparison files pending redistribution clearance are excluded.
- Corrects default future ΔT, which rose 1.3 s per year from the last observation (2026-04-01) although the observed value is nearly flat. The new default, `match_value_and_rate` / `matchValueAndRate`, continues the observed rate and returns slowly to the published parabola. This lowers default ΔT by about 1 s at the start of 2027 and 4.6 s in 2030, so UT1-based results after the last observation change. Pass `match_endpoint` / `matchEndpoint` for the previous values.
- Fixes an endless loop in Swift and Python eclipse searches for some fractional `scan_step_days` / `scanStepDays` values. Results for the default two-day step are unchanged.

## 1.1.1 — prepared, not published

- Replaces the fixed 60-degree solar batch cutoff with per-day hour-angle conditioning and altitude-rate guards, checked even when previous days supply seeds.
- Retains the original careful search wherever a prediction is uncertain, with unchanged physical geometry, scalar outputs, tolerances and four event statuses.
- Records three-city benchmarks, a 55–70-degree latitude series, annual status/root audits and unchanged external-key/canon comparisons.

## 1.1.0 — development milestone

- Reduces the paired ordinary-latitude annual solar rise/set batch from 666.4 ms to 40.94 ms on release Swift / Apple M4 Max through fully refined predicted roots; keeps scalar published outputs and polar/grazing/lunar scans unchanged. The explicit scan strategy remains available.
- Adds kernel-independent mean/true obliquity and longitude/obliquity nutation accessors; accepts eclipse windows longer than 370 days within coverage.
- Documents the already-public whole-sign cusps and event altitude API, reserved vector model field, migration semantics and measured integration results.
- Closes the old position-throughput goal as measured rather than met, based on the real adoption workload; no position optimization or additional celestial scope.

## 1.0.0 — development milestone

### M6 — release readiness

- Profiled complete apparent positions; reduced exact SPK lookup/record overhead without changing the model. The 100,000 positions/s target remains unmet; measured figures are published.
- Added the pinned all-vector release gate, visible convention profiles, no-kernel positive checks, and fail-closed integrity/coverage handling. Offline PR checks remain a separate tier.
- Verified iOS arm64 device and simulator, added Swift 6 shared-Ephemeris concurrency and immutable-storage checks, and documented memory, kernels, accuracy and adoption conventions.
- Imported and reran M5 secondary eclipse keys, closing that validation gap. No packages, tags or releases have been published by this work.

### M5 — eclipses

- Added global solar/lunar next-event searches and ordered enumeration, TT-preserving input, hybrid-track classification and selectable lunar shadow enlargement.
- Validated counts, types and TT times against the NASA canons and supplied independent reference keys. Local visibility and contact circumstances are outside this API.

### M4 — rise and set

- Added topocentric Sun/Moon searches and daily paired batches with explicit disc, refraction, pressure, temperature, horizon and elevation choices.
- Four results distinguish crossings, always-above/below and no requested event, with separate opposite-event and tangency reasons. Improved annual event batches without interpolating positions.
- Added typed kernel-coverage errors and documented kernel-independent angles/time.

### M3 — angles

- Added IAU sidereal time, ARMC, Ascendant/MC and whole-sign cusps, polar errors and ordered chart batches.
- Made mean-equinox sidereal output the default for planets and angles; apparent sidereal output remains selectable. Finite longitude inputs normalize modulo 360°.

### M2 — apparent positions

- Added geocentric/heliocentric positions, frame and correction options, daily rates, mean/true nodes and batch entry points.
- Added explicit ayanamsa epochs and opt-in J2000 compatibility anchors, fitted to a reference implementation, not published historical definitions.
- Compared the complete pipeline with recorded JPL Horizons output and independent external keys; documented heliocentric, node and rate conventions.

### M1 — foundation

- Added parallel Swift/Python calendars, split Julian dates, published/observed ΔT, UT1/TT/TDB and immutable type 2/3 SPK reading.
- Added pinned JPL downloads, lossless subsets, JPL testpo validation, permissively licensed ERFA integration, provenance and clean-room checks.
