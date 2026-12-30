# Provenance

This document records both the current public validation corpus and historical
work with a larger, non-public comparison suite. Historical results are not
claims that every underlying test vector can be downloaded from this repository.

Historical references below to a “validation team” or similarity scan record the maintainer-supplied comparison reports as received, not evidence of an independently verified human audit. Scan output, scope and settings were not supplied; the project did not rerun those scans. AI tools assisted development and documentation, as disclosed in the [README](../README.md#authorship).

## Maintainer-supplied ayanamsa compatibility anchors

**The reference implementation is Swiss Ephemeris 2.10.03**, reading
JPL-derived data files as an external black box. The maintainer supplied five
exact binary64 epoch anchors, including Lahiri, at JD 2451545.0 TT (J2000),
mean of date without nutation. Nirayana's `reference_j2000` mode adopts these
numerical values and propagates them using the project's independently
implemented epoch-anchor model and pinned ERFA IAU 2006 precession.
The five constants are compatibility fits; their provenance label remains
**fitted to a reference implementation at J2000, not published**. In
particular, Lahiri is not independently derived
from the Indian Calendar Reform Committee's 1955 report. The exact constants,
source and conventions are in [AYANAMSA-ANCHORS.md](AYANAMSA-ANCHORS.md).

Swiss Ephemeris source, ports and wrappers were not consulted or used in the
implementation. Numerical black-box comparison is distinct from incorporating
a reference implementation or using its code as a dependency. Nirayana has no
affiliation with the reference's authors or providers. Historical local
Swift and Python reruns reproduced zero failures on all 230 supplied ayanamsa
keys, with maximum error 0.0010049504908238305 arcsec. This is consistent with
the validation team's rounded report of 0.001 arcsec. Those keys are part of
the withheld numerical corpus described below, so that particular 230-row
result is not independently reproducible from the public checkout alone.

## Public validation versus withheld comparison files

The public source contains **10 files / 2,807 rows** in the
[hash-pinned manifest](../tests/vectors/manifest.json). The historical
[M6 full-kernel run](M6-VALIDATION.md) used **22 files / 7,786 rows**;
the difference is 12 externally supplied numerical comparison files with
4,979 rows. These are comparison inputs and expected numerical outputs, not
source code from the reference implementation. The 12 files are withheld
pending redistribution clearance, even though they were authorized for use
in the original local validation. Authorization to run a comparison does
not establish permission to redistribute its raw input bytes. No
redistribution licence is asserted for the omitted files. Their names,
row counts and previously recorded SHA-256 hashes follow; the hashes and
the historical reports identify the evidence but cannot replace the raw
bytes. They are not inputs to the public release gate.

| Withheld comparison file | Rows | SHA-256 recorded in provenance |
| --- | ---: | --- |
| `m1-calendar-reference.jsonl` | 78 | `1a1992c376d2293a074737fa1444891cae16c26a2f0057c4d9625fe7ea0d948b` |
| `m1-delta-t-reference.jsonl` | 31 | `57f7188d88cc6cea394d0ff30181befd6f6146fc0badfc1af27a6af313315944` |
| `m2-ayanamsa-reference.jsonl` | 230 | `ef0c950a0112258af088d1c93a4aa6d7d2b3e431fa76fb1950f12fcd95546e62` |
| `m2-positions-reference.jsonl` | 1,152 | `2b61863dabc462a4169a0b5c2886bd827d921a8722ea16c8960b51c39be6dbd0` |
| `m2-positions-parity.jsonl` | 1,152 | `c298461351de75921ed663cf7a4782612d9417e943c423a9f1e106aa0a24a635` |
| `m2-pipeline-reference.jsonl` | 420 | `75382d3c984cd985bcb065057e505a88a498bac3c3960ff1c323ba6066933947` |
| `m3-angles-reference.jsonl` | 760 | `66c231ed811fb96be98a43580000e0368a691a3d17715659a50bdedf9a979e08` |
| `m3-sidereal-positions-reference.jsonl` | 384 | `cb0fe28ea5f0b70fdac402417fe2f647f1d09121a073c31eb13cde6018a110dd` |
| `m4-events-reference.jsonl` | 348 | `21167a9334b9d6787d60b8b42bbef2af515a6579a6008c97313f8b32e01f1507` |
| `m4-ayanamsas-reference.jsonl` | 96 | `f72e8d342191bbbe67cd335229b30a022d1c51922f5c2f2f4d9b4cc4d75b2988` |
| `m5-solar-reference.jsonl` | 328 combined with lunar | `0c87e14c65bffeb21c8d0638fbfb88f094d58d7200fdd5829938a8c0db368ce4` |
| `m5-lunar-reference.jsonl` | included in combined count | `8153cb66588f142006540c254c9b841bacdb17d620e41cfc3aad509fbfdc07dd` |

The externally supplied `m3-sidereal-time-reference.jsonl` is **not** one of
the 12 omitted files: all 256 rows are present in the public manifest.
The remaining historical evidence and comparison profiles are documented
in [AYANAMSA-ANCHORS.md](AYANAMSA-ANCHORS.md),
[M3-FOLLOWUP.md](M3-FOLLOWUP.md), [M4-FOLLOWUP.md](M4-FOLLOWUP.md),
[M5-REFERENCE.md](M5-REFERENCE.md), [M6-VALIDATION.md](M6-VALIDATION.md) and
the later sections of this document.

Anyone can run the current public gate without Swiss Ephemeris. With the
test dependencies installed and the pinned full JPL DE440 kernel available
(the tool can fetch and verify it):

```sh
python3 -m pip install './python[test]'
python3 tools/release_gate.py --kernel-name de440.bsp
python3 tools/check_clean.py
```

The complete public run must execute all 2,807 manifest rows; the PR tier
is explicitly a limited logic check, not a complete release gate. Tests that
need the 12 omitted files are skipped in the public Swift/Python suites;
historical parity scripts requiring them are excluded from public CI.
See [RELEASE-GATE.md](RELEASE-GATE.md) for the reproducibility contract and
[ACCURACY.md](ACCURACY.md) for distinctions between astronomical accuracy,
compatibility comparisons and informational parity. The public JPL Horizons
position validation (665 rows) does not depend on the withheld comparison
files.

## M2 external validation follow-up

The maintainer reports 2,954 external keys: planet/Moon longitude, latitude
and distances pass; the five ayanamsas agree to 0.001 arcsec with J2000 TT
anchors fitted to the reference. The maintainer subsequently supplied exact
binary64 decimal anchors and authorized importing all four external key files.
Their complete hashes and compatibility status are recorded in the anchor
inventory above. The initial aggregate finding was an attributed team report;
local reruns are recorded separately with their actual residuals.
Mean-node differences reach 0.31 arcsec, and the maintainer permits 0.5 arcsec
when retaining the published IERS 2003/Simon et al. 1994 polynomial. The pinned
ERFA `faom03.c` documentation and coefficients confirm that edition. Nutation
is included by the default true-equinox frame rotation. No reference source
or implementation was inspected.

The team reports heliocentric Mercury/Venus/Mars differences up to 0.64 arcsec;
the explicit solar-observer convention is now summarized in SPEC.md. Their
speed residuals remain flat over 10–3600 s steps; reference rate failures are
excluded from acceptance at the maintainer's request, without changing the
independent JPL rate checks. Node keys now omit radial quantities; this
implementation retains zero range and radial rate for both node directions.

Batch API additions to `Positions.swift`, `positions.py` and `ephemeris.py`
reuse the existing published equations and immutable per-instant values.
Batch tests and benchmarks check reuse and equivalence; they introduce no new
astronomical coefficients or external scientific expected values.

All first-party code is newly written under MIT from the public specifications
listed in SPEC.md. The historical scientific key corpus includes recorded JPL sources and four
hash-verified maintainer-supplied external M2 files. The four M2 files are
withheld from the public release as described above; current public inputs are
identified by the manifest. Validation-team reports are attributed separately
below.
The source inventory below and linked component inventories cover M1.

| Path | Origin / public reference |
| --- | --- |
| Package.swift, package metadata, CI and repository tools | Original project configuration and policy implementation |
| Sources/Nirayana/ and python/nirayana/ | NAIF DAF/SPK specifications; Meeus calendar equations; published delta T tables; ERFA API |
| tests/, Tests/, python/tests/ | JPL testpo.440, independently derived structural properties and maintainer vectors |
| Sources/CERFA/ | Official ERFA 2.0.1 release, BSD-3-Clause; exact commit and file hashes below |

No scientific verification is claimed until the corresponding checks run.

## Vendored ERFA pin

Official release v2.0.1, annotated tag 944bc0956f1d236e5982ee63930e060e60ec85f9,
commit `9915ba38c9365f8b0738269b8c2ac1fdd5f8dee3` (2023-10-13).
Obtained from https://api.github.com/repos/liberfa/erfa/tarball/v2.0.1.
The tag API was resolved to the commit above. No repository was cloned.
M1 vendors only `src/dtdb.c`, `src/erfa.h`, `src/erfam.h` and `LICENSE`;
all bytes are unchanged. Unused routines and mutable leap-second facilities
are not linked. Python pins pyerfa 2.0.1.5, whose ERFA version is checked
at runtime and in cross-language validation.

| Vendored path | SHA-256 |
| --- | --- |
| Sources/CERFA/dtdb.c | 228bd7c7c1c88dda44c29a076f289c968f64d77a2dc389138b03ab5d1d442105 |
| Sources/CERFA/include/erfa.h | 9549553b95ca2fbbcdcabcc69d82fb3cdd376c28b03c2793200138ff55727088 |
| Sources/CERFA/include/erfam.h | 0da6313033aacf9c64533a7e74be49ecda97b4aaa87e134f98287e4ff279886f |
| Sources/CERFA/LICENSE | b1858f9a263f22c438a455a32945da51a31a0ae25a21055da13bb7ed57cc3b51 |

## First-party foundation integration

| Source file | Provenance |
| --- | --- |
| Sources/Nirayana/Ephemeris.swift | Original immutable API composition using the documented SPK and Instant APIs; no external implementation |
| python/nirayana/ephemeris.py | Identical original API composition and operation order |
| python/nirayana/__init__.py | Original public exports |
| bench/Probe.swift | Original deterministic state sampling and wall-clock benchmark; no external keys |
| bench/run.py | Original cross-language numerical comparison and report formatting |
| tools/horizons_spot_check.py | Official JPL Horizons API documentation and recorded geometric vector response, tests/references/horizons-moon.json |
| tools/check_clean.py | Original implementation of repository clean-room rules |
| python/tests/test_clean.py, Tests/NirayanaTests/CleanTests.swift | Original positive and negative repository policy controls |
| Package.swift, python/pyproject.toml, .github/workflows/ci.yml | Original SwiftPM/Python/CI project configuration |

[SPK file inventory](PROVENANCE-SPK.md), [time file inventory](PROVENANCE-TIME.md)
and [data-tool file inventory](PROVENANCE-DATA.md) form part of this provenance
record and enumerate each component's sources. Numeric observations and
published polynomial tables retain the notices in [NOTICE-TIME.md](NOTICE-TIME.md).

Additional original integration tests:
`Tests/NirayanaTests/CalendarVectorTests.swift` and
`python/tests/test_calendar_vectors.py` consume only recorded JPL Horizons
calendar anchors from `tests/vectors/calendar-horizons.jsonl`.
`tools/validate_vectors.py` also dispatches these calendar keys.
Their source is `tests/references/horizons-calendar.json` (retrieved 2026-09-22)
and `horizons-moon.json` (2026-09-21); query parameters, raw responses and source
hashes are preserved. BCE years are converted to astronomical numbering by
1 minus the printed BCE year; no other values are altered.

`python/LICENSE` and `python/NOTICE` reproduce the project and data licence notices
inside Python distributions; these are not additional third-party code.

## Validation-team report (2026-09-22)

The maintainer reports that the independent validation team checked 78 calendar
keys in both directions, using Gregorian and proleptic Julian calendars and
weekday: all 78 matched exactly. The team also reports an independent code
similarity scan against the reference implementation with **zero shared
6-token code patterns and zero shared numeric constants**. These are the team's
reported results, not scans rerun by this project. The key files, scan output,
and scanner scope/settings were not supplied with this report. No excluded
source code was accessed to record these findings.

The team reports delta T differences no greater than 0.21 s from 1850 through
2026, about 4.8 s by 2030, 90 s by 2100 and 232 s by 2200, and up to about
187 s before 1750. These are reported comparison results, not accuracy bounds.
The published model remains unchanged. The historical source-edition audit is
recorded in [DELTA-T-AUDIT.md](DELTA-T-AUDIT.md).

`tools/validate_vectors.py` and `python/tests/test_validation_runners.py` use
original dispatch, comparison and model-override logic based on VECTORS.md and
the maintainer's constant-model contract. Synthetic runner controls test
plumbing and rejection behavior; they are not scientific reference keys.
`tools/audit_delta_t.py` independently evaluates the two published coefficient
tables using decimal arithmetic; no external implementation is consulted.


## Validation-team clarification: lunar tidal acceleration

The maintainer reports that the year-1000 residual is the reference's tidal-
acceleration adjustment: −25.85 arcsec/century² gives the original 2016 knot
1467.654 s; the reference's DE431 default −25.80 gives 1463.504 s. The earlier
1463.5 s report was rounded. The audit now records this resolution while
retaining the distinction between the 2016 and revised 2020 tables.

The maintainer supplies DE440's value as −25.936 arcsec/century² and reports
choice-dependent ΔT effects of 0 s from 1950 onward, 0.098 s at 1900, 0.78 s
at 1800, 29.5 s at 1000 and 232 s at −720. These numerical reports are
recorded in TIME.md with attribution; no correction formula is inferred from
them. The default remains the published fit at −25.85 arcsec/century² with
no adjustment for the loaded ephemeris. An explicit optional adjustment is
reserved for future implementation.

The team reports that regenerated ΔT keys now include its reference tidal-
acceleration setting in `conventions` and reproduce exactly. Those files
have not been supplied for a local rerun. This clarification changes only
documentation; no runtime model, vector expectations or runner code changes.


## M2 implementation sources (recorded before code)

| Files | Origin |
| --- | --- |
| Sources/Nirayana/Positions.swift, python/nirayana/positions.py | Original composition of DE440 states and the published equations in POSITIONS.md; ERFA API calls, no external astrology implementation |
| Sources/Nirayana/Ayanamsa.swift, python/nirayana/ayanamsa.py | Original parameterized epoch-anchor model, IAU 2006 general precession from ERFA p06e and optional nut06a; no unsourced historical constants |
| Sources/CERFA/bridge.c, Sources/CERFA/include/bridge.h | Original MIT flat-array adapter for unchanged ERFA functions |
| Additional Sources/CERFA C routines | Unchanged pinned ERFA 2.0.1 BSD-3; PROVENANCE-ERFA-M2.md records dependencies and hashes |
| tools/vendor_erfa.py | Original dependency selection and hash manifest generation from the pinned permissive archive |
| tools/validate_vectors.py, python/tests/test_positions.py, Tests/NirayanaTests/PositionTests.swift, python/tests/test_validation_runners.py | Maintainer contract, original comparison/control logic; scientific keys only from JPL or supplied maintainer files |
| tools/horizons_positions.py | Official JPL Horizons API/manual and complete recorded queries/responses |
| bench/Probe.swift, bench/m2.py | Original parity, throughput and timing measurement logic |

An unrestricted bibliographic search returned incidental excluded-library
snippet links; they were not opened or used. Only primary publications and
pinned ERFA source are implementation evidence. No excluded source code was
read, downloaded or consulted. Published historical definitions remain
unverified; the maintainer-supplied black-box numerical fits are confined to
explicit compatibility mode with the provenance stated above.


M2 Horizons records: `tests/references/horizons-positions.json` contains 19
complete official query responses (ten geocentric and nine heliocentric,
excluding Sun-at-Sun). Each response's UTF-8 result hash and complete URL are
preserved. `tools/horizons_positions.py` derives 285 fixture-range and 380
full-kernel rows in `tests/vectors/positions-horizons*.jsonl` from those data.
The queries specify seven epochs (1800, 1900, 1995, 2000, 2025, 2100, 2200)
and adjacent speed samples, apparent ICRF directions, range and time offsets.

Frame conversion of the independent directions uses pinned ERFA `ecm06` plus
longitude nutation, or `pnm06a`/`pmat06`; expected Cartesian states are never
computed by Nirayana. Speeds derive from the two adjacent Horizons directions.
The exact requested Julian days are retained because the response prints fewer
decimal places; using its rounded labels as the speed interval loses precision.
Post-1962 UTC labels are converted with the response's DUT1. Each row pins
TT−UT1 after subtracting ERFA TDB−TT from the recorded TDB−UT quantity. These
are derived JPL keys, not keys supplied by an astrology implementation.

The imported external M2 files supply 230 ayanamsa reference rows, 1,152
position reference rows, 420 pipeline reference rows and 1,152 analytic-parity
rows. Their immutable bytes are hash-tested. Local reports keep JPL-derived
truth, external JPL-grade reference and analytic parity separate; no constants
or models are fitted to analytic parity. The Python full-DE440 position run
retains 14 known heliocentric angular failures; rates are informational by
maintainer instruction. All 1,152 geocentric reference rows pass position
acceptance, and parity has zero sign/nakshatra/pada/D60 boundary changes in
these sampled keys. See VALIDATION-M2-REFERENCE.md and VALIDATION-M2-ANALYTIC.md.

## M3 sources (recorded before code)

- `Sources/Nirayana/Angles.swift`, `python/nirayana/angles.py`: original
  vector-plane intersection derivation in ANGLES.md, using pinned ERFA and
  IERS Conventions (2010) chapter 5 for sidereal time and true obliquity.
  ERFA `hd2ae` documentation supplies horizon/latitude conventions; no external
  astrology code or numerical coefficients are used for the angle geometry.
- Time/Ephemeris adapters, vector runners, tests and benchmark additions:
  original API composition and validation logic from the maintainer's contract.
- Additional ERFA routines: unchanged official 2.0.1 files from the already
  downloaded pinned release, commit `9915ba38c9365f8b0738269b8c2ac1fdd5f8dee3`.
  A separate M3 hash inventory records added files. Original C adapters are MIT.
- M3 JPL checks: only official Horizons responses, recorded parameters, source
  hashes and explicit frame/time conventions. The existing M2 independent
  Horizons harness also evaluates the carried-over heliocentric discrepancy.
- The accepted M2 head is the M3 branch base; the M2 PR is still open/unmerged
  at branch creation. M3 external key files are not yet present in the authorized
  external vectors directory. No other part of that repository was inspected.


### M3 completed extraction and verification

`tools/horizons_m3.py` is original MIT acquisition/extraction code drawing on
[JPL Horizons documentation](https://ssd.jpl.nasa.gov/horizons/manual.html)
(quantities 7, 20, 30, 45, 49; ICRF geometric vectors; Earth site coordinates)
and the M2 time/frame extractor. `tests/references/horizons-m3.json` preserves
13 official query parameter sets, UTC retrieval timestamps, complete responses
and their SHA-256 hashes. No reference implementation was queried or inspected
for M3. All 648 orientation rows and 18 solar-origin rows are independently
extracted from these JPL records, with the derivation recorded in M3-REPORT.md.
They are not direct Horizons Ascendant/MC outputs: ERFA supplies the declared
frame conversion and independent numeric horizon/meridian root searches supply
the chart geometry. The shared ERFA frame model limits the independence of
that part of the check. Native Horizons sidereal observations and their
unadjusted residuals are retained separately as convention diagnostics.

`Tests/NirayanaTests/AngleTests.swift`, the solar-origin addition to
`PositionTests.swift`, `python/tests/test_angles.py`, and the solar-origin
addition to `test_positions.py` use those recorded numerical keys plus
structural geometry/time-scale identities. `bench/AngleProbe.swift`, changes
to `bench/Probe.swift`, and `bench/m3.py` are original MIT deterministic parity
and timing probes; their outputs are not scientific expected-value keys.
The public exports, adapters, package source list and CI changes are original
API/build integration. Additional unchanged ERFA routines and SHA-256 hashes
are enumerated in [PROVENANCE-ERFA-M3.md](PROVENANCE-ERFA-M3.md).

The M2 heliocentric discrepancy is closed as **reference convention-divergent**:
Mercury, Venus and Mars match independent Horizons longitude to
0.00000291 arcsec over the reference's six probe epochs each, versus the
reference comparison's 0.6416718334 arcsec bound. The source frame is apparent
ICRF (quantity 45), transformed to the declared IAU 2006 ecliptic/equinox of
date, not the native non-Earth-observer ecliptic quantity 31. The M2 production
pipeline is unchanged. This resolves the sampled discrepancy, not a claim of
exhaustive equivalence at every epoch. M2 supplied numeric files remain
byte-identical; their reference-comparison report is preserved.


### M3 external validation follow-up

The maintainer reports 1,652 external checks: tropical chart angles through
±89.5 degrees and polar errors pass, while ERFA-based sidereal time agrees
within 1.3e-9 seconds. The reference's future sidereal-time drift reaches
0.127 seconds; replacement sidereal-time keys use ERFA and reference angle
keys exclude dates after 2050. These are maintainer findings, independently
of the locally imported row counts recorded in the follow-up report.

The maintainer identifies the needed sidereal convention as mean-equinox
longitude minus the ayanamsa (previous outputs retained longitude nutation).
The follow-up uses the existing published ERFA mean/true frame transforms and
`nut06a` longitude nutation, with original MIT API selection and tests. No
reference source is used. Only the authorized numeric vectors directory was
read. Three M3 files were copied byte-for-byte with source/copy SHA-256 checks;
full identities and local measured results are recorded in M3-FOLLOWUP.md.
Compatibility ayanamsa anchors remain fitted to a reference implementation at
J2000, not published; neither these anchors nor standalone ayanamsa values
change. The maintainer's historical-use statement motivates the default;
this work does not claim a new independent survey of Indian ephemerides.


## M4 sources and planned changes (recorded before implementation)

Rise/set source, tests, vector adapters and benchmarks will be original MIT
code derived from the observer equations, bracketed root search and explicit
conventions in RISE-SET.md. The existing permitted DE440/ERFA pipeline is
reused; additional physical constants come from NGA WGS84, IAU 2015 B3 and
NAIF PCK00011, with public overrides. Refraction cites Bennett (1982) and
Meeus; independent city records come only from official USNO/NOAA services,
with exact queries and response hashes retained. No excluded source is read.
The accepted M3 head 89047165225aa7b3fecbac395447e3164121dddf is the M4 base.
Coverage additions inspect the already hash-pinned full/small kernels and
existing lossless subsets; no ephemeris coefficient changes or fallback.


### M4 implemented source inventory and evidence

All new project code is original MIT; vendored ERFA is unchanged.

| Files | Sources and derivation |
| --- | --- |
| `Sources/Nirayana/Events.swift`, `python/nirayana/events.py` | WGS84 ellipsoid/rotation; IERS/ERFA orientation; existing DE440 apparent pipeline; IAU B3 solar radius; NAIF PCK00011 lunar radius; Bennett/Meeus refraction; NASA NAG2-175 pp. 4–6 tropospheric pressure equation. Original extrema/bracket search and four-status classification. |
| `Sources/Nirayana/Coverage.swift`, `python/nirayana/coverage.py` | NAIF SPK segment coverage metadata; original interval union/intersection and date diagnostics. Full/small kernel identities remain pinned in fetch_de440.py. |
| modified `Ephemeris`, `Positions`, `Angles`, `SPK` Swift/Python files and Python exports | Existing recorded M1–M3 sources; coverage guards and a topocentric observer offset into the original apparent pipeline. No reference-compatibility fit or changed ephemeris coefficients. |
| `Tests/NirayanaTests/EventTests.swift`, `python/tests/test_events.py`; adjusted Python position tests | Recorded JPL keys, recorded USNO times, mathematical invariants, independently sampled altitude topology and constructed tangent geometry. Synthetic adapter values test runner dispatch only and are not accuracy keys. Old out-of-kernel polynomial-node tests now assert the deliberate coverage policy in CI and retain full-range checks when a full kernel is supplied. |
| `tools/validate_vectors.py` | Maintainer's event contract, exact status/reason matching and latitude-dependent tolerances; all model/options forwarded explicitly. |
| `tools/horizons_events.py` | Official JPL Horizons quantities 4,20,30,49; original interpolation and UT1/TT conversion. Local output chooses brackets only. Expected roots derive from independently returned altitude/range, with the explicitly documented limb/refraction equations. |
| `tools/usno_events.py` | Official USNO one-day endpoint and definitions; original query recording and minute-resolution comparison. No third-party code. |
| `tools/event_options.py`, `tools/coverage_report.py` | Original sensitivity measurements and actual kernel-header/size/hash reporting. No self-generated scientific truth keys. |
| `bench/EventProbe.swift`, `bench/m4.py`, modified `bench/Probe.swift` | Original Swift/Python parity and single-thread batch benchmark orchestration. Supplemental synthetic cases are parity only. |
| `Package.swift`, `.github/workflows/ci.yml` | Build registration and CI invocation only; no numerical algorithms. |

M4 numeric records come only from official JPL and USNO endpoints. Each exact
query and response digest is retained alongside its data. JPL currently reports
DE441 and its native Earth-site orientation; Nirayana uses DE440, IAU 2006/2000A,
and omits polar motion. The measured comparison is a tolerance test across these
explicit model differences, not a claim of identical physical models.
USNO supplies minute-rounded city times, unsuitable as two-second precision keys.
No M4 validation-team keys or additional reference implementation source were
read. The user-authorized four-status distinction is an API requirement, not a
reproduction of the reference's ambiguous circumpolar return code.

Recorded artifact identities:

| Artifact | Rows/records | SHA-256 |
| --- | ---: | --- |
| `tests/references/horizons-events.json` | 32 | `edb8458288b1400be4d02a14227742e98e899f67a1530faa8c08bad40dfd8b33` |
| `tests/references/usno-m4.json` | 18 | `080116e3ab7292178bab5020063a6020bf35b2de002e5a72c2cb8bd76281e2f8` |
| `tests/vectors/events-horizons.jsonl` | 192 | `013d296374f448f188b0b0b88b154099b51f066dd1c952cde13a5e4a9dc2a144` |

### M4 external validation follow-up

The maintainer supplies numeric-only M4 event and additional sidereal-ayanamsa
position keys, copied only from the authorized `vectors/` directory. Source
and destination SHA-256 were checked before use:

- `m4-events-reference.jsonl`: 348 rows,
  `21167a9334b9d6787d60b8b42bbef2af515a6579a6008c97313f8b32e01f1507`.
- `m4-ayanamsas-reference.jsonl`: 96 position rows,
  `f72e8d342191bbbe67cd335229b30a022d1c51922f5c2f2f4d9b4cc4d75b2988`.

The reported 348 passing statuses, 172 timed events, two corrected keys,
Vostok long-window result, station-date residual and refraction comparison
are maintainer findings, not independently sourced reference internals.
Compatibility ayanamsa anchors remain fitted to a reference implementation at
J2000, not published. No new anchors or excluded source are adopted.

Follow-up event optimizations will use the same published equations and ERFA
routines as M4. Original MIT bridge code will expose the existing orientation
matrix to avoid repeated evaluations, and an original bracketed secant search
will refine exact function samples. No ERFA vendor source is changed, no new
numerical dependency is added and no reference formula is copied.

Implemented follow-up inventory: `Events.swift`/`events.py` add original MIT
observer preparation, call-local exact-sample reuse and safeguarded weighted
secant refinement. Original MIT `Sources/CERFA/bridge.c` and `include/bridge.h`
expose the already computed matrix to `eraGst06`; vendor ERFA routines remain
unchanged. The private `Positions.swift`/`positions.py` context accepts that
matrix without recomputation. `Angles.swift`, `angles.py` and the Python
Ephemeris wrapper remove the unnecessary kernel guards; their equations do
not change. `validate_vectors.py` adds validation-only tolerance fields.

`tools/m4_reference.py` is an original MIT hash audit and explicitly labeled
in-memory comparison-profile adapter. `EventTests.swift`,
`SiderealConventionTests.swift`, `test_events.py`, `bench/EventProbe.swift`
and `bench/m4.py` add supplied-key coverage, kernel-independent angle checks,
tolerance rejection, exact-sample reuse and cross-language comparisons.
No new third-party source or numerical dependency is used. Follow-up results,
limitations and paired original/current benchmarks are in M4-FOLLOWUP.md.
The unmodified key hashes above still identify the committed files.

## M5 planned source inventory (recorded before implementation)

`Sources/Nirayana/Eclipses.swift`, `python/nirayana/eclipses.py`: original MIT
vector shadow geometry and bracketed search, from the geometric definitions in
Espenak and Meeus's Five Millennium Canons, NASA solar catalogue/coordinate
notes and lunar shadow-enlargement equations. Reuses this project's DE440/ERFA
position pipeline; no external implementation source or eclipse short series.
Public API wiring in `python/nirayana/ephemeris.py` and `__init__.py` is original.
`tools/canon_eclipses.py`: original extraction, hash verification and enumeration
comparison of NASA's published century tables in `tests/data/canon/`, with
source URLs and byte hashes in `sources.json`. Numerical data credit: Eclipse
Predictions by Fred Espenak (NASA's GSFC). No reference-software data is used
as an independent authority. `tools/validate_vectors.py` eclipse runners,
`bench/EclipseProbe.swift`, `bench/m5.py`, `python/tests/test_eclipses.py`,
`Tests/NirayanaTests/EclipseTests.swift`: original MIT validation, parity and
benchmark plumbing using NASA-derived values and structural properties.


### M5 implementation evidence

The branch starts at accepted M4 head `07ba95c8ee76be1e2ea7d0d4962a637214329b7f`;
origin/main still held the scaffold at M5 start. The PR therefore includes the
unmerged milestone ancestry and targets main as requested. No history was
rewritten, no other remote added, and no excluded implementation source read.

`Sources/Nirayana/Time.swift` and `python/nirayana/time.py` add original TT-to-UT1
fixed-point inversion preserving the supplied split TT; ERFA 2.0.1 supplies
TDB−TT, as in M1. `bench/Probe.swift`, `Package.swift` and CI integrate the new
probe and parity check. The source inventory above is now implemented.
The first SPEC was committed before eclipse code. Tests use only preserved
NASA data plus mathematical invariants; no secondary reference keys have yet
been supplied for M5. The 1986 hybrid regression caught and corrected the
cosine factor in the exact tangent-cone cross section, without changing radii
or fitting any constant to that event.

`tests/data/canon/sources.json` records the URLs and SHA-256 hashes of eight
NASA century pages and two convention tables retrieved 2026-09-25. `catalogue.jsonl` is regenerated by
`tools/canon_eclipses.py --extract`; `tests/vectors/eclipses-canon.jsonl` by
`--vectors`. Every vector retains the source entry identifiers, URLs, hashes
and TT designation. Independent borderline classifications come from
[NASA shadow tables 1-4, 1-5 and 1-6](https://eclipse.gsfc.nasa.gov/LEcat5/shadow.html).
The numerical table credit is **Eclipse Predictions by Fred Espenak (NASA's
GSFC)**. Those public numerical records are validation inputs only and are
never imported by either runtime library. The canons use VSOP87/ELP positions;
Nirayana retains DE440. Results and conventions are in `M5-REPORT.md`.

`.gitattributes` preserves the NASA HTML snapshots byte for byte and exempts
only those raw inputs from whitespace lint; it does not alter their contents
or hashes. First-party code and generated numeric records retain normal checks.

## M6 planned inventory and external validation

M6 begins at merged main `0e4000a5701ccec0834b5de65dc99ebbf7facffc`.
`tools/release_gate.py`, its manifest and tests: original MIT inventory,
strict function dispatch and release acceptance logic built on existing vector
runners. `bench/ReleaseProbe.swift`, `bench/release.py`, profiling and iOS
verification helpers: original measurement/build plumbing. Swift/Python
position and SPK optimizations, if justified by profiling, retain their
original DE440/ERFA basis; each algorithm change will be documented before
implementation. Concurrency tests use only structural repeatability invariants.
No new external numerical algorithm or excluded source is authorized or used.

The maintainer reports M5 secondary validation of 375 event comparisons
(186 solar, 189 lunar), across four shared enumeration windows and individual
next-event keys: exact counts/types, maximum TT differences 8.7 s solar and
4.7 s lunar. Supplied files are 162 solar rows and 166 lunar rows (each contains
four range rows); their nested events account for the comparison totals.
Hashes verified before import:

- `m5-solar-reference.jsonl`: `0c87e14c65bffeb21c8d0638fbfb88f094d58d7200fdd5829938a8c0db368ce4`
- `m5-lunar-reference.jsonl`: `8153cb66588f142006540c254c9b841bacdb17d620e41cfc3aad509fbfdc07dd`

Only the authorized numeric vectors directory was read. TT expectations are
the reference's UT plus its own ΔT; no conversion through Nirayana's ΔT was
used to manufacture agreement. Local rerun figures will be recorded below.
The M6 brief also reports **two independent similarity scans with zero shared
code patterns**. The earlier M1 report specifically states zero shared six-
token patterns and zero shared numeric constants. Scope, settings and raw
outputs for the second scan were not supplied; these are maintainer-reported
results, not scans rerun by this project against excluded source.

### M6 completed source inventory and local evidence

| Changed or new path | Origin / validation basis |
| --- | --- |
| `Sources/Nirayana/SPK.swift`, `python/nirayana/spk.py` | Original immutable target indexing, internal membership-check elimination and whole-record Swift decoding. NAIF segment priority, bounds and Clenshaw operation order are unchanged. Specification recorded before code in SPEC.md. |
| `Tests/NirayanaTests/ConcurrencyTests.swift`, `StorageTests.swift` | Original repeatability and input-mutation invariants, using the committed JPL subset. These are safety properties, not generated accuracy keys. |
| `tools/release_gate.py`, `python/tests/test_release_gate.py`, `tests/vectors/manifest.json` | Original inventory/integrity, explicit comparison-profile and failure-control logic. Existing recorded keys drive positive paths; synthetic failures test tooling only. |
| `bench/ReleaseProbe.swift`, `bench/release.py`, adjusted `bench/Probe.swift` and `Package.swift` | Original timing, process-memory and sampler workload plumbing. Apple task-info APIs measure process memory; no external astronomical formula is introduced. |
| `.github/workflows/ci.yml`, `tools/check_ios.sh`, package metadata and release documentation | Original packaging, iOS build and validation configuration. No registry publishing or merge automation. |

The exact SPK optimization preserves prior benchmark checksums bit for bit.
All 276 pre-M6 Python tests and 56 Swift tests (including the first new
concurrency test) passed against the full kernel; final checks are recorded
in M6-REPORT.md. The M5 supplied-key rerun reproduces maximum TT residuals
**8.6859270334 s solar** and **4.6684418917 s lunar**, with all 375 compared
events matching count/type; see M5-REFERENCE.md. This supersedes the M5-time
statement that no secondary keys had been supplied.

Two additional M1 files were copied only from the authorized numeric directory.
No separate expected digest was supplied; these hashes were recorded at import:

- `m1-calendar-reference.jsonl`, 78 rows: `1a1992c376d2293a074737fa1444891cae16c26a2f0057c4d9625fe7ea0d948b`
- `m1-delta-t-reference.jsonl`, 31 diagnostic rows: `57f7188d88cc6cea394d0ff30181befd6f6146fc0badfc1af27a6af313315944`

The ΔT file retains an older oracle-name metadata field and a 0.1-second
diagnostic bound. It is evaluated as a published-model diagnostic rather
than relabelled as regenerated exact model data. Its raw bytes and metadata
are preserved. The gate's manifest pins all external files and documents
each adaptation in RELEASE-GATE.md; no excluded source code was accessed.

## M7 sources recorded before implementation

`Events.swift` / `events.py` search work uses original spherical hour-angle
geometry from the already permitted astronomical references and the existing
fully apparent topocentric altitude implementation. Any pre/post implementation
snapshots are regression evidence only, not independent truth keys. Search,
benchmark and instrumentation helpers are original MIT plumbing. A public
orientation accessor will expose the existing ERFA IAU 2006 precession and
2000A nutation quantities without new numerical constants or external code.
Eclipse window changes reuse the existing DE440 search and bounds. API tests
use existing recorded primary keys and structural identities. Adoption and
README comparative measurements are attributed to the maintainer's integration
report; the downstream application's repository and excluded implementation
remain off limits. No new external source is used for those comparisons.


### M7 completed source inventory

| Changed or new source | Origin / validation basis |
| --- | --- |
| `Sources/Nirayana/Events.swift`, `python/nirayana/events.py` | Original spherical hour-angle seed, finite-difference extrapolation of preceding event offsets, and fully evaluated Newton/secant refinement. Published apparent geometry, constants and ERFA code are unchanged. Ordinary-geometry eligibility and original scan fallback are specified in SPEC.md and RISE-SET.md. No excluded source or fitted position model. |
| `Sources/Nirayana/Angles.swift`, `python/nirayana/angles.py`, `time.py`, `__init__.py` | Thin public degree-valued accessors for the existing pinned ERFA `pfw06` / `nut06a` quantities. No new numerical tables. |
| `Sources/Nirayana/Eclipses.swift`, `python/nirayana/eclipses.py` | Original input validation change removing the 370-day cap; existing search and kernel checks remain. |
| `bench/AdoptionProbe.swift`, `adoption.py`, `adoption_parity.py`, modified `Probe.swift` / `EventProbe.swift` | Original timing, sampling workload, implementation-regression snapshot and language-comparison plumbing. Implementation snapshots and scan comparisons are not independent truth keys. |
| `Tests/NirayanaTests/AdoptionTests.swift`, `python/tests/test_adoption.py` | Original consumer contract, coverage, root/status preservation and ERFA accessor checks against existing permitted models; no generated accuracy keys. |
| `tools/validate_vectors.py` | Original explanatory error for reserved ΔT selector metadata; no relaxation of the contract. |
| `Package.swift`, `python/pyproject.toml`, `.github/workflows/ci.yml` | Original benchmark registration, 1.1 candidate metadata and automatic language-parity check. No publication step. |

M7 adds no external vector file and changes no pinned vector bytes, manifest
or acceptance profile. The independent corpus is the previously recorded JPL,
NASA and maintainer-supplied data. All 7,786 rows and 40,616 measured fields
have identical before/after residuals, with no changed scalar event times,
statuses or reasons. The optimized batch's separately disclosed sub-microsecond
root movements and benchmark/profile methodology are in M7-REPORT.md.
Maintainer integration comparisons in ADOPTION.md and README.md are attributed
reports; neither that application's source nor the excluded implementation
was accessed to reproduce them. Raw process profiles and large implementation
snapshots remain outside the repository because they include local paths
or exceed the repository size limit.

## 1.1.1 sources recorded before implementation

The per-day conditioning change in `Events.swift` / `events.py` uses the same
original hour-angle equation and fully apparent altitude pipeline as M7.
The existing dimensionless 0.9 and altitude-rate 0.0005 degrees/second guards
will be applied to every day's full root evaluations, including extrapolated
seeds, replacing the geographic cutoff. No new source, fitted ephemeris value
or independent truth key is introduced. New benchmark and regression helpers
are original MIT instrumentation; their implementation snapshots test change,
not astronomical accuracy. Existing pinned numeric files remain immutable.

The maintainer reports acceptance of M7: all 13 externally supplied files pass,
0 of 16,896 downstream chart numbers changed over seven births, and the annual
solar batch at 27 N improved from 692.7 to 41.2 ms (1.6 times the replaced
library). These are attributed external results, not a local inspection of the
downstream application or excluded source. Released 1.1.0 is the maintainer's
merge commit 23fc12e; the stale local candidate tag was refreshed before work.


### 1.1.1 completed source inventory and evidence

| Source | Origin and purpose |
| --- | --- |
| `Sources/Nirayana/Events.swift`, `python/nirayana/events.py` | Original application of the already documented hour-angle and rate bounds to each full daily root sample. No published physical constants, ERFA, root arithmetic or careful-search code changed. |
| `bench/LatitudeProbe.swift`, `bench/latitude.py`, modified `bench/Probe.swift` and `bench/adoption.py` | Original timing, scan comparison, split-time/status snapshots, path counters and Swift/Python parity instrumentation. Snapshot values are regression evidence, not new truth keys; the common audit tool now accepts a report title. |
| `python/tests/test_latitude_events.py`, modified Python/Swift adoption tests | Original per-day conditioning and seed-bypass invariants, with real DE440 geometry. Existing solstice exact-scan assertions remain; new seasonal cases check the microsecond contract and status equality. |
| `Package.swift`, `.github/workflows/ci.yml`, `python/pyproject.toml` | Original probe registration, annual latitude parity CI and 1.1.1 candidate version metadata. |

All 7,786 pinned rows and 40,616 measured residuals remain unchanged from a
fresh 1.1.0 snapshot. The independent JPL/NASA and supplied numeric sources
are those already recorded above; no new external file or excluded source
was accessed. The native 14-site annual batch audit has zero status/reason
changes and at most 0.542236 microseconds of root movement from 1.1.0, which
is explicitly disclosed in LATITUDE-REPORT.md. Benchmark cities use declared
coordinates, UT-midnight windows and an additional local-mean-midnight control;
no downstream implementation or undisclosed application settings were inferred.

## TypeScript port sources recorded before implementation

The port translates this repository's own Swift and Python code and its vendored
ERFA 2.0.1. No other implementation, port or package is a source.
Equations, constants and defaults are those already cited in SPEC.md and the
documents named below; the port adds no numerical convention of its own.

| New source under `typescript/` | Origin / public reference |
| --- | --- |
| `src/errors.ts`, `src/options.ts`, `src/math.ts`, `src/index.ts` | Original. Typed errors and defaults mirror the Python and Swift public API; vector algebra is elementary. |
| `src/calendar.ts` | `python/nirayana/calendar.py`; Meeus, Astronomical Algorithms, chapter 7. |
| `src/deltaT.ts`, `src/deltaTData.ts` | `python/nirayana/time.py` and the tables attributed in NOTICE-TIME.md; the data file is written by `tools/generate_time_data.py`. The future join is the `match_value_and_rate` rule derived and specified in TIME.md. |
| `src/time.ts` | `python/nirayana/time.py`, TIME.md; ERFA `dtdb`. |
| `src/spk.ts`, `src/coverage.ts` | `python/nirayana/spk.py`, `coverage.py`, SPK.md; NAIF SPK and DAF Required Reading. |
| `src/node.ts` | Original file loading for Node; no numerical content. |
| `src/erfa/*.ts` | Translated from the vendored `Sources/CERFA/*.c` (ERFA 2.0.1, commit `9915ba38c9365f8b0738269b8c2ac1fdd5f8dee3`, BSD-3-Clause). Each file names its C routines. `src/erfa/LICENSE` is the verbatim ERFA licence. |
| `src/ayanamsa.ts` | `python/nirayana/ayanamsa.py`, AYANAMSA-ANCHORS.md; ERFA `p06e`, `nut06a`. |
| `src/positions.ts`, `src/ephemeris.ts` | `python/nirayana/positions.py`, `ephemeris.py`, POSITIONS.md. |
| `src/angles.ts` | `python/nirayana/angles.py`, ANGLES.md. |
| `src/events.ts` | `python/nirayana/events.py`, RISE-SET.md. |
| `src/eclipses.ts` | `python/nirayana/eclipses.py`, SPEC.md M5 and its cited NASA pages. |
| `test/*.ts`, `bench/typescript_parity.py` | Original. Accuracy keys come only from the pinned `tests/vectors/` files. Comparisons with Python and with pinned pyerfa 2.0.1.5 are parity evidence, never accuracy keys. |

## Command-line tool sources recorded before implementation

`Sources/NirayanaCLI/` and `Tests/NirayanaCLITests/` are original MIT code. The
tool parses arguments, calls the public `Nirayana` API and formats results; it
adds no astronomical equation, coefficient or expected value.

| Source | Origin and purpose |
| --- | --- |
| `Arguments.swift`, `Commands.swift`, `Output.swift`, `NirayanaCommand.swift` | Original parsing, formatting and exit codes over the public library API. The statement that UTC and UT1 differ by less than 0.9 s follows IERS Conventions (2010). |
| `KernelStore.swift` | JPL URL, exact sizes, SHA-256 pins and cache path are copied from this repository's `tools/fetch_de440.py`; a test compares the two. Hashing uses the platform's CryptoKit, or the system `sha256sum` where CryptoKit is absent. Ignoring a relative `XDG_CACHE_HOME` follows the [XDG Base Directory Specification](https://specifications.freedesktop.org/basedir-spec/latest/). No new package dependency. |
| `Tests/NirayanaCLITests/` | Original tests. Numbers are compared with direct library calls on the committed test subset, so they check the tool's wiring and are not accuracy evidence. |
| `packaging/homebrew/nirayana.rb` | Original draft formula following Homebrew's published formula documentation. |

## Optional Skyfield implementation comparison

`tools/compare_skyfield.py` is original MIT comparison plumbing calling the
published Nirayana 1.2.0 Python API and the permitted MIT-licensed Skyfield
1.53 / jplephem 2.24 APIs against the same pinned JPL DE440s data file. See
[the experiment](SKYFIELD-COMPARISON.md) for the API references, exact
isolated dependency versions and licences, data hash, finite inputs,
conventions and observed residuals. No reference implementation source,
third-party code, or withheld comparison file was used or reproduced. This
is implementation-agreement evidence only, not independent astronomical
truth or an addition to release-gate accuracy keys. No runtime dependency,
package, kernel, historical vector, or release-gate configuration changed.
