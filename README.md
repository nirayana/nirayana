# Nirayana

**Build with the sky.** An MIT-licensed sidereal ephemeris for Swift, Python and TypeScript, using NASA JPL DE440 for planetary positions.

[![Try the demos](docs/showcase/demos.svg)](https://nirayana.org/#look)
[![Quickstart](docs/showcase/quickstart.svg)](#install)
[![Validation](docs/showcase/validation.svg)](docs/RELEASE-GATE.md)

[Read the v1.2.0 release notes](docs/releases/1.2.0.md).

## Built with Nirayana

| Astral Journey | Your Sky |
| --- | --- |
| [![Astral Journey sidereal chart](docs/showcase/astral-journey.webp)](https://astral.sidc.ai/) | [![Your Sky interactive wheel](docs/showcase/your-sky.webp)](https://sky.sidc.ai/) |
| Read a sidereal birth chart, explore planetary aspects, and follow dasha periods. | Recreate the sky at a moment that matters and share it. |

What would you build? Try an anniversary sky postcard, opt-in chart prompts for a dating app, or a private mood journal alongside lunar phases.

## What the library does

Swift, Python and TypeScript provide
planetary positions, explicit ayanamsa anchors, calendars and time scales,
sidereal time, chart angles, Sun/Moon rise and set, and global solar/lunar
eclipse searches.

Positions and events raise typed coverage errors; there is no analytic
fallback. Angles and sidereal time need no kernel. Historical ayanamsa
anchors remain open; explicit anchors and opt-in compatibility fits are
available. Read the [adoption conventions](docs/CONVENTIONS.md),
[complete release validation](docs/M6-VALIDATION.md) and
[measured performance](docs/M6-PERFORMANCE.md) before integrating.

The complete default apparent pipeline measures about **17,300 positions/s**
for a single-body series and **72,800/s** for many bodies at an instant on
single-threaded arm64 Swift. The 100,000/s target is **closed as measured, not met**: the first real sidereal
many-body integration measured 39.3 ms against 43.9 ms for the library being
replaced. M7 leaves positions unchanged. See [the adoption guide](docs/ADOPTION.md). The 1.0 365-day paired sunrise/sunset baseline at 45° was **0.65 s**; M7
**1.1.0: 40.94 ms** for that paired ordinary-latitude batch. Measurements
and scope are in [the M7 report](docs/M7-REPORT.md). These include the full
models, not reduced-accuracy substitutes. [The 1.1.1 report](docs/LATITUDE-REPORT.md)
adds city comparisons and the 55–70° latitude series, with per-day careful search.

## Accuracy and validation

| Milestone / quantity | Independent authority | Validated inputs | Worst error / result |
| --- | --- | ---: | --- |
| M1 SPK states | JPL testpo.440 | 11,354 supported components over full coverage; 412 committed CI components | 7.11×10⁻¹⁵ au position; 2.08×10⁻¹⁷ au/day velocity; published 10⁻¹³ bound met |
| M1 calendar | JPL Horizons and independent reference implementation | 12 + 78 rows, both calendar directions including weekday | Exact |
| M1 ΔT | Published 2016 / Addendum 2020 tables and observed USNO/IERS data; independent reference diagnostic | Published-knot audit and 31 supplied diagnostic rows | No universal cross-model bound; historical edition, tidal setting and future extrapolation differ; [audit](docs/DELTA-T-AUDIT.md) |
| M2 planet/Moon apparent coordinates | JPL Horizons (DE441, recorded frame conversion with ERFA) | 665 rows, including 1800–2200 probes | Longitude 0.022767″; latitude 0.010554″; longitude rate 6.60×10⁻⁷ °/day |
| M2 ayanamsa compatibility | Independent reference implementation | 230 rows, five fitted J2000 anchors | 0.001005″; fitted, not published |
| M2 reference positions/pipeline | Independent reference implementation | 1,152 position + 420 pipeline rows; separate 1,152 analytic parity rows are descriptive | Planet/Moon coordinates and distances pass; mean node up to 0.31″ and heliocentric up to 0.641672″ are declared conventions; reference rates informational |
| M3 sidereal time | ERFA IAU 2006/2000A | 256 supplied rows, plus 324 recorded orientation rows | 1.3×10⁻⁹ s against ERFA |
| M3 angles and sidereal bodies | JPL Horizons/ERFA and independent reference implementation | 324 independent angle rows; 760 supplied angle + 384 body rows | Ascendant 0.053780″ maximum in combined gate; exact cusps and supported polar statuses; one 400° rejection expectation replaced by an explicit normalization check |
| M4 rise/set | JPL Horizons | 192 timed rows | 0.030448 s below 60°; 0.347305″ altitude residual at higher latitude |
| M4 event conventions | Independent reference implementation | 348 status rows, including 172 timed events | All statuses; 7.613603 s with refraction, 0.131001 s without; declared refraction-model difference |
| M5 eclipses | NASA Five Millennium Canons | 683 solar + 698 lunar events; 604 enumeration rows | Exact counts/types; greatest/maximum TT error 0.610 s solar, 15.370 s lunar |
| M5 eclipses | Independent reference implementation | 186 solar + 189 lunar comparisons in 328 rows, including four shared enumeration windows | Exact counts/types; TT error 8.685927 s solar, 4.668442 s lunar |

Counts distinguish vector rows, contained events and measured fields; they
are not additive independent epochs. The [release gate](docs/RELEASE-GATE.md)
executes all **10 files / 2,807 rows**, displaying enforced and informational
comparisons separately. Benchmarks, mathematical invariants and Swift/Python
parity support correctness but are not independent accuracy authorities.

## What accuracy claims mean

With matched conventions and its best JPL-derived data configuration, an
independent mature reference agrees with Nirayana within the reported
comparison tolerances. DE440 is newer than that configuration's DE431-derived
data; planetary differences are generally milliarcseconds. That does not
establish universal superiority over another implementation.

The maintainer measured materially larger differences against that reference's
data-file-free fallback: 0.16″ on the Moon, 0.57″ on Mars and up to 45″ on the
true node. These are attributed comparisons, not measurements we reproduced
by loading excluded software. On sidereal time after about 2030, ERFA verifies
Nirayana's IAU result while the independent reference drifts by up to 0.127 s.
Nirayana is narrower in scope: **no asteroids, no fixed stars, and one house
system (whole sign)**. Sources, model choices and the validation tables define
the claim; they do not imply every application-level result is identical.

## Install

Swift 6, iOS 18 or macOS 14; Linux is tested in CI. The SwiftPM manifest is at
the repository root. For the published release, install by version:

```swift
.package(url: "https://github.com/nirayana/nirayana.git", from: "1.2.0")
```

Add the `Nirayana` library product to your target. Python is supported on the
releases that still receive updates, 3.11 to 3.15:

```sh
pip install nirayana
```

Python uses NumPy and pyerfa 2.0.1.5 (ERFA 2.0.1). Swift vendors the matching
ERFA routines and headers under their BSD-3-Clause licence.

TypeScript runs in browsers and in the latest Node LTS releases, 22, 24 and 26,
with no dependencies:

```sh
npm install nirayana
```

The command-line tool installs with Homebrew:

```sh
brew install nirayana/tap/nirayana
```

## Fetch data and use the foundation

From a source checkout, download a kernel into the user cache. The downloader
verifies both its exact size and pinned SHA-256 on downloads and cache reuse:

```sh
python3 tools/fetch_de440.py de440.bsp
# Smaller alternative, years 1850 to 2149:
python3 tools/fetch_de440.py de440s.bsp
```

Pass the printed path to your application; full data is never bundled in the
package. Swift (`kernelURL` is the local data file URL):

```swift
import Foundation
import Nirayana

let eph = try Ephemeris(url: kernelURL)
let t = try Instant(ut: 2451545.0)  // Input is UT1, not UTC.
let moon = try eph.state(target: 301, center: 399, at: t)
print(moon.position, moon.velocity) // J2000 axes: km and km/s

let date = try CalendarDate(year: 2000, month: 1, day: 1, hour: 0.1)
let jd = try date.toJulianDate()
let restored = try jd.toCalendar()
assert(restored == date) // Exact decimal-hour round trip.
```

Python (`kernel_path` is the local data file path):

```python
from nirayana import CalendarDate, Ephemeris, Instant

eph = Ephemeris(kernel_path)
t = Instant(2451545.0)  # Input is UT1, not UTC.
moon = eph.state(301, center=399, at=t)
print(moon.position, moon.velocity)  # J2000 axes: km and km/s

date = CalendarDate(2000, 1, 1, hour=0.1)
jd = date.to_julian_date()
assert jd.to_calendar() == date
```

A scalar binary64 Julian day cannot retain every decimal hour exactly. The
split `JulianDate` representation does; its scalar `value` rounds. No leap
seconds are applied. The default delta T combines the Addendum 2020 historical
spline, a pinned USNO/IERS observed table and a documented parabolic
extrapolation. The default join continues the last observed value and 12-month
rate and returns slowly to the parabola; it is a project convention, not a
published result. Use
`ConstantDeltaT` or your own immutable `DeltaTModel` when a different convention
is required. See [the full time specification](docs/TIME.md).

## Apparent positions and sidereal output

Both APIs default to geocentric apparent ecliptic coordinates with the true
equinox of date and return degrees, au, degrees/day and au/day:

```swift
let p = try eph.position(.moon, at: t)
print(p.longitude, p.latitude, p.distance, p.longitudeSpeed)
let mean = try eph.position(.mars, at: t,
    options: PositionOptions(equinox: .meanOfDate, solarDeflection: false))
```

```python
p = eph.position("moon", t)
print(p.longitude, p.latitude, p.distance, p.longitude_speed)
mean = eph.position("mars", t, equinox="mean_of_date", solar_deflection=False)
```

`lightTime`/`light_time`, `solarDeflection`/`solar_deflection`, `aberration`,
and `precessionNutation`/`precession_nutation` are individually switchable.
Use `origin`, `frame`, `equinox`, and `planetReference`/`planet_reference` for
geometry. The planetary default is barycenter; requesting an unavailable
center fails explicitly. Node names are `.meanNode`/`"mean_node"` and
`.trueNode`/`"true_node"`.

For several bodies at one instant, share the frame and observer work:

```swift
let chart = try eph.positions([.sun, .moon, .mars], at: t)
let track = try eph.positionSeries(.moon, at: [t, laterInstant])
```

```python
chart = eph.positions(["sun", "moon", "mars"], t)
track = eph.position_series("moon", [t, later_instant])
```

Results preserve input order and use the same options and full daily rates as
scalar calls. M6 many-body batches measured 72,800 apparent positions/s, with the same
results and rates as scalar calls; unique-instant series measured 17,300/s.
Both APIs share an immutable ephemeris safely across threads.

For sidereal output, supply an `Ayanamsa` anchor (TT epoch, mean offset) and
optional nutation. `anchorTT` and `anchorDegrees` below are your verified or
fitted parameters; no historical value is implied by the example:

```swift
let definition = try Ayanamsa(.lahiri, epoch: anchorTT,
                             epochDegrees: anchorDegrees, includeNutation: false)
let sidereal = try eph.position(.moon, at: t, zodiac: .sidereal(definition))
```

```python
from nirayana import Ayanamsa, Sidereal

definition = Ayanamsa("lahiri", epoch_jd=anchor_tt,
                     epoch_degrees=anchor_degrees, include_nutation=False)
sidereal = eph.position("moon", t, zodiac=Sidereal(definition))
```

The five supplied compatibility fits can instead be selected explicitly:

```swift
let fitted = try Ayanamsa(.lahiri, anchorMode: .referenceJ2000)
```

```python
fitted = Ayanamsa("lahiri", anchor_mode="reference_j2000")
print(fitted.provenance)
```

Provenance: **fitted to a reference implementation at J2000, not published**.
These fits carry the reference's choices, including precession handling; they
are not independent derivations of historical definitions. A future published
Lahiri definition will be the primary path, with these retained as compatibility
mode. [Exact constants and file hashes](docs/AYANAMSA-ANCHORS.md).

Sidereal positions and angles now default to **mean-equinox longitude minus
ayanamsa**, excluding longitude nutation. To retain the previous behavior:

```swift
let priorConvention = Zodiac.sidereal(fitted, convention: .apparent)
```

```python
prior_convention = Sidereal(fitted, convention="apparent")
```

Pass this zodiac to either positions or angles. For positions, the default
selects the mean output frame; the apparent option preserves your requested
frame/equinox. For angles, the default removes longitude nutation from the
true-equinox Ascendant/MC before subtracting the ayanamsa. GAST, true obliquity,
ARMC and standalone ayanamsa values stay unchanged. An explicitly nutated
ayanamsa still contributes its requested offset. See the
[external M3 follow-up](docs/M3-FOLLOWUP.md).

Bare historical names still require explicit anchors. `tropical` is
exactly zero. See [equations and open conventions](docs/POSITIONS.md), including
true-ecliptic meaning, finite-distance solar deflection and node geometry.

## Sidereal time and chart angles

No kernel is needed for these Instant methods. Times are UT1, longitude is
positive east and normalized modulo 360 (400° equals 40°), sidereal time is hours in [0,24), and chart angles are degrees.

```swift
let gast = try t.siderealTime(kind: .apparent, longitude: 78)
let angles = try t.angles(latitude: 27.15, longitude: 78, zodiac: .sidereal(fitted))
print(angles.ascendant, angles.mc, angles.armc, angles.wholeSignCusps)
let window = try eph.angleSeries(at: instants, latitude: 27.15, longitude: 78)
```

```python
gast = t.sidereal_time(kind="apparent", longitude=78)
angles = t.angles(latitude=27.15, longitude=78, zodiac=fitted)
print(angles.ascendant, angles.mc, angles.armc, angles.whole_sign_cusps)
window = eph.angle_series(instants, latitude=27.15, longitude=78)
```

Omit zodiac for tropical output; use mean/`.mean` for GMST. Batch input is an
ordered sequence of Instants. High latitudes through ±89° are supported except
at horizon/ecliptic coincidence or tangency, where there is no unique strictly
rising point. Exact ±90° returns a typed pole error. At high latitudes MC can
share Ascendant's sign; whole-sign cusps still follow Ascendant's sign exactly.
See [geometry and conventions](docs/ANGLES.md).

## Command line

`nirayana` runs the Swift library from a terminal, on macOS 14 or Linux. Install
it with Homebrew, or build it from a source checkout:

```sh
swift build -c release --product nirayana
.build/release/nirayana --help
```

```sh
nirayana fetch-data                 # DE440s, 33 MB from JPL; --full for DE440
nirayana positions --date 2026-12-25 --ayanamsa lahiri
nirayana angles --lat 27.15 --lon 78
nirayana rise sun --lat 27.15 --lon 78 --date 2026-12-25 --utc-offset +05:30
nirayana set moon --lat 27.15 --lon 78
nirayana eclipses 2027
```

Add `--json` for scripts. Errors go to standard error with exit code 1 for a
failure, 2 for bad arguments, 3 when planetary data is missing and 4 for a date
outside the data file. `angles` needs no data. Nothing is downloaded unless you
run `fetch-data`, which shares its cache with `tools/fetch_de440.py`. The cached
file's size and SHA-256 are checked after download and each time a command reads
it. `--kernel PATH` uses a file you already have, without that check.

Clock times minus `--utc-offset` are read as UT1. UTC differs from UT1 by less
than 0.9 s, and the tool applies no correction. Named ayanamsas, including
`lahiri`, are the fitted `reference_j2000` anchors, not published definitions.

## App data subsets

For an app bundle, retain only a date interval and explicitly selected NAIF
targets. This example covers 1800-01-01 through 2200-01-01 in TDB:

```sh
python3 tools/subset_spk.py /path/to/de440.bsp /path/outside/repository/app.bsp \
  --start-jd 2378496.5 --end-jd 2524593.5
```

All 14 default segments take **43,544,576 bytes** for that interval. Coefficient
records are copied unchanged; boundary-sensitive tests require bit-identical
states relative to the original. Include the required center chains when
selecting `--targets`. Only the **4,360,192-byte** 1990–2030 test subset is
redistributed, under `tests/data/`. No full kernels or Git LFS are used.
See [exact coverage, sizes and measured memory](docs/KERNELS.md) for DE440s,
full DE440 and the subset, plus verified iOS build details.

## TypeScript

`typescript/` holds a pure TypeScript port with the same defaults and no runtime
dependencies. The core takes the kernel as bytes and runs in browsers;
`nirayana/node` adds file loading. See [usage, checks and parity](docs/TYPESCRIPT.md).

```ts
import { Instant } from 'nirayana';
import { openEphemeris } from 'nirayana/node';

const eph = await openEphemeris(kernelPath);
const moon = eph.position('moon', Instant.fromCalendar(2026, 3, 21));
```

## Validation and development

All three languages run the same JPL testpo.440 vector keys. Recorded JPL Horizons
queries provide 665 apparent position rows in five frame configurations,
plus geometric spot checks, with the DE441 versus DE440 difference disclosed. Reports contain counts, maximum and 99th-percentile
errors and failures. See [the M2 report](docs/M2-REPORT.md) and [M1 report](docs/M1-REPORT.md),
[specification](docs/SPEC.md), [vector contract](docs/VECTORS.md) and
[provenance](docs/PROVENANCE.md).

NASA eclipse-canon enumeration covers every event in DE440s: 683 solar and
698 lunar eclipses, with exact counts/types and maximum TT errors of 0.61 s
and 15.37 s respectively. See [the full table](docs/M5-CANON.md). The independent
validation team reports 78 exact calendar matches against external keys,
including weekdays, and now 2,954 M2 external keys with the model-specific
residuals detailed in the M2 report; see provenance for the reported similarity scan. The
four M2 files have now been imported with verified hashes and rerun locally.
All 230 ayanamsa keys pass, with maximum error 0.00100495 arcsec; the documented
heliocentric residuals remain visible in the M2 report and are now classified
as convention-divergent after independent Horizons checks (max 0.000003″).
An independent reference implementation was used only as an external black-box
test oracle. Nirayana has no affiliation with its authors or providers.

```sh
python3 -m pip install './python[test]'
python3 -m pytest python/tests
swift test --scratch-path /tmp/nirayana-build
python3 tools/check_clean.py
```


The public source candidate omits 12 comparison files pending redistribution clearance. The numerical gate checks every file in the public manifest. Historical reports include the separate private suite and describe its broader coverage. The Python and Swift tests that require the private files are marked as skipped. The M2 and M4 parity scripts need the private files and are excluded from public CI.

PR CI uses only the committed test subset; release validation verifies the selected
large-kernel hash and cannot pass with omitted rows. To run full-range tests, fetch DE440,
obtain JPL testpo.440 from its recorded source and extract full-range vectors:

```sh
python3 tools/extract_testpo.py --help
```

Set `NIRAYANA_DE440` to the full kernel and `NIRAYANA_FULL_VECTORS` to the
extracted JSONL file, then run both suites. Keep build outputs, environments
and large datasets outside the source tree. [Contributing](CONTRIBUTING.md)
describes the source restrictions, sign-off requirement and milestone gates.

## Public sources and licences

The implementation is built from NAIF's SPK and DAF specifications; Park,
Folkner, Williams and Boggs (2021), DE440/DE441, AJ 161:105;
IAU SOFA/ERFA documentation; Meeus's *Astronomical Algorithms*; and the
Stephenson–Morrison–Hohenkerk 2016 paper and Addendum 2020 with primary
USNO/IERS observations. M2 also uses the *Explanatory Supplement to the Astronomical Almanac*
(3rd edition), IERS fundamental arguments and IAU 2006/2000A. The Indian
Calendar Reform Committee report (1955) remains the required Lahiri anchor
source; its numerical definition is unresolved. NASA eclipse canons provide M5
count, type and TT validation. JPL Horizons and testpo provide independent
numerical references. Exact links and per-file sources are in provenance.

Nirayana code is MIT; vendored ERFA and its TypeScript translation are BSD-3-Clause. Historical numerical tables
retain their CC-BY-4.0 attribution. See [LICENSE](LICENSE), [NOTICE](NOTICE)
and [time-data attribution](docs/NOTICE-TIME.md). JPL ephemeris data is downloaded
at use time, apart from the small test subset.

## Sun and Moon rise/set

```swift
let observer = try Observer(latitude: 27.15, longitude: 78, elevationM: 0)
let options = EventOptions(disc: .upperLimb, refraction: .bennett,
                           pressureHpa: 1010, temperatureC: 10, horizonDegrees: 0)
let rise = try eph.nextRise(.sun, after: t, at: observer, options: options)
switch rise {
case .event(let time): print(time.ut.value)
case .alwaysAbove: print("Above the horizon throughout the window")
case .alwaysBelow: print("Below the horizon throughout the window")
case .noEvent(let reason): print(reason.rawValue)
}
let year = try eph.riseSetSeries(.sun, start: t.ut, days: 365, at: observer, options: options)
```

```python
from nirayana import Observer, EventOptions
observer = Observer(latitude=27.15, longitude=78, elevation_m=0)
options = EventOptions(disc="upper_limb", refraction="bennett", pressure_hpa=1010,
                       temperature_c=10, horizon_degrees=0)
rise = eph.next_rise("sun", t, observer, options=options)
print(rise.status, rise.time.ut.value if rise.time else rise.reason)
year = eph.rise_set_series("sun", t, 365, observer, options=options)
```

The search window is `(start, start + window_days]`, default one UT1 day.
Single-event calls preserve the start Instant's ΔT unless a model is passed;
daily batches evaluate the supplied/default model each day. Lunar parallax is
always included. Pressure zero means vacuum with the fixed pressure model;
elevation alone does not enable dip or estimate pressure. See the
[full conventions and measured effects](docs/RISE-SET.md) before choosing app
defaults. The [coverage table](docs/SPEC.md#m4-riseset-and-coverage-recorded-before-implementation)
gives exact native dates and sizes for DE440s, DE440 and the 1800–2200 subset.

M4 follow-up: [external validation and performance audit](docs/M4-FOLLOWUP.md).
Event comparison rows may set `absolute_tolerance_seconds` and
`absolute_tolerance_arcsec`; these do not change the computed event or relax
status/reason matching. The Bennett model remains unchanged.


## Global eclipses

```swift
let start = try Instant(year: 2024, month: 1, day: 1)
let end = try Instant(year: 2025, month: 1, day: 1)
let next = try eph.nextSolarEclipse(after: start)
let all = try eph.eclipses(from: start, through: end) // Solar and lunar, ordered.
let lunar = try eph.eclipses(from: start, through: end, body: .lunar,
    options: EclipseOptions(shadowEnlargement: .chauvenet))
print(next?.time.tt as Any, all.count, lunar.count)
```

```python
from nirayana import Instant, EclipseOptions
start = Instant.from_calendar(2024, 1, 1)
end = Instant.from_calendar(2025, 1, 1)
next_event = eph.next_solar_eclipse(start)
all_events = eph.eclipses(start, end)
lunar = eph.eclipses(start, end, body="lunar",
    options=EclipseOptions(shadow_enlargement="chauvenet"))
print(next_event.time.tt if next_event else None, len(all_events), len(lunar))
```

Enumeration uses (start,end]; next searches are strictly after their input,
within `windowDays` / `window_days` (default 370 days). A bounded empty search
returns nil/None. Times expose TT for canon comparisons and UT1 for callers;
no leap seconds are applied. Danjon enlargement is the default; Chauvenet can
add faint penumbral eclipses or change a marginal type. A hybrid is identified
from the cone on the central track, including entry and exit. Eclipse radii,
Earth flattening, centre offsets and numerical search settings are explicit.
Internal light-time and track probes require coverage; requested intervals
need a 1000-second margin at kernel endpoints. See [SPEC](docs/SPEC.md#m5-eclipse-conventions-implementation-contract)
and the [vector contract](docs/VECTORS.md#m5-eclipse-runners).

## Release checks and contribution

From a source checkout with Python test dependencies installed:

```sh
python tools/release_gate.py --kernel-name de440.bsp
python tools/check_clean.py
```

This runs all pinned external files, including older JPL keys beyond DE440s.
For an offline PR logic check use `--tier pr`; it explicitly does not certify
a complete release. See [the gate contract](docs/RELEASE-GATE.md),
[CONTRIBUTING](CONTRIBUTING.md), [CHANGELOG](CHANGELOG.md) and
[per-file provenance](docs/PROVENANCE.md). No reference source is needed or
permitted for development or validation.
