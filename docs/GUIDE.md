# Guide

How to use each part of Nirayana, with its conventions and options. New here? Start with the [README](../README.md).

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
is required. See [the full time specification](TIME.md).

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
mode. [Exact constants and file hashes](AYANAMSA-ANCHORS.md).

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
[external M3 follow-up](M3-FOLLOWUP.md).

Bare historical names still require explicit anchors. `tropical` is
exactly zero. See [equations and open conventions](POSITIONS.md), including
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
See [geometry and conventions](ANGLES.md).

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
[full conventions and measured effects](RISE-SET.md) before choosing app
defaults. The [coverage table](SPEC.md#m4-riseset-and-coverage-recorded-before-implementation)
gives exact native dates and sizes for DE440s, DE440 and the 1800–2200 subset.

M4 follow-up: [external validation and performance audit](M4-FOLLOWUP.md).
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
need a 1000-second margin at kernel endpoints. See [SPEC](SPEC.md#m5-eclipse-conventions-implementation-contract)
and the [vector contract](VECTORS.md#m5-eclipse-runners).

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
See [exact coverage, sizes and measured memory](KERNELS.md) for DE440s,
full DE440 and the subset, plus verified iOS build details.

## TypeScript

`typescript/` holds a pure TypeScript port with the same defaults and no runtime
dependencies. The core takes the kernel as bytes and runs in browsers;
`nirayana/node` adds file loading. See [usage, checks and parity](TYPESCRIPT.md).

```ts
import { Instant } from 'nirayana';
import { openEphemeris } from 'nirayana/node';

const eph = await openEphemeris(kernelPath);
const moon = eph.position('moon', Instant.fromCalendar(2026, 3, 21));
```
