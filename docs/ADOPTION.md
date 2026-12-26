# Adopting Nirayana

The **1.1.0** development milestone includes the orientation accessor, longer eclipse windows
and predictive solar batch; cusps and event altitude were already in 1.0.0.
The **1.1.1** milestone replaces the fixed latitude cutoff with daily geometric
conditioning. See [the latitude report](LATITUDE-REPORT.md) for timings and audits.

Nirayana exposes explicit physical and time conventions. Start with the
[conventions table](CONVENTIONS.md), select a hash-verified JPL kernel covering
your application's dates, and compare outputs with those choices held fixed.
Swift requires Swift 6 / iOS 18 or macOS 14; Python 3.11 to 3.15 is supported.
UT means UT1, never implicitly UTC. Angles are degrees, distances au, rates per day.

## Call mapping

| Operation | Swift | Python | Migration detail |
| --- | --- | --- | --- |
| One position | `eph.position(.moon, at: t, zodiac: zodiac)` | `eph.position("moon", t, zodiac=zodiac)` | Includes all three daily rates. Select apparent/geometric, observer origin and frame explicitly when comparing. |
| Many bodies at an instant | `eph.positions(bodies, at: t, zodiac: zodiac)` | `eph.positions(bodies, t, zodiac=zodiac)` | Shares per-instant orientation and observer geometry. Preserve input order. |
| Ayanamsa | `definition.degrees(at: t)` | `definition.degrees(t)` | Explicit TT epoch/offset, or opt-in `referenceJ2000` / `reference_j2000`; **fitted to a reference implementation at J2000, not published**. |
| Sidereal time | `t.siderealTime(kind: .apparent, longitude: east)` | `t.sidereal_time(kind="apparent", longitude=east)` | Returns hours in [0,24). `.mean` / `"mean"` selects GMST. No kernel needed. |
| Ascendant, MC, ARMC, cusps | `t.angles(latitude: lat, longitude: east, zodiac: zodiac)` | `t.angles(latitude=lat, longitude=east, zodiac=zodiac)` | `wholeSignCusps` / `whole_sign_cusps` already contains all twelve cusps. This was public in 1.0; don't reconstruct it in the adapter. |
| Obliquity and nutation | `t.earthOrientation()` | `t.earth_orientation()` | New in 1.1: mean/true obliquity, nutation in longitude/obliquity, all degrees at TT, IAU 2006/2000A; no kernel. |
| One rise or set | `eph.nextRise(.sun, after: t, at: observer)` / `nextSet` | `eph.next_rise("sun", t, observer)` / `next_set` | Four statuses, window strictly after start and inclusive of end. Scalar searches retain the exact 1.0 search. |
| A year of rise and set | `eph.riseSetSeries(.sun, start: t.ut, days: 365, at: observer)` | `eph.rise_set_series("sun", t, 365, observer)` | Use the paired batch for the M7 speed improvement. A loop of independent scalar calls does not get this optimization. |
| Current altitude | `eph.eventAltitude(.sun, at: t, observer: observer)` | `eph.event_altitude("sun", t, observer)` | Already public in 1.0. Swift returns named fields; Python returns `(center, semidiameter, clearance)`. See meanings below. |
| Next eclipse | `eph.nextSolarEclipse(after: t, windowDays: 730)` / `nextLunarEclipse` | `eph.next_solar_eclipse(t, window_days=730)` / `next_lunar_eclipse` | 1.1 accepts longer finite positive windows. The whole requested interval must fit the kernel and probe margins; no silent truncation. |
| Eclipse enumeration | `eph.eclipses(from: t, through: end)` | `eph.eclipses(t, end)` | Ordered global events, (start,end]. Compare TT against canon times. No local visibility/contact API. |
| Calendar to Julian date | `CalendarDate(...).toJulianDate()` | `CalendarDate(...).to_julian_date()` | Select Gregorian or proleptic Julian explicitly. Split date retains decimal-hour precision. |
| Julian date to calendar | `jd.toCalendar()` | `jd.to_calendar()` | Weekday is Monday=0. Scalar JD is a rounded representation of the split value. |

## Swift integration example

```swift
import Nirayana

let eph = try Ephemeris(url: kernelURL)
let t = try Instant(year: 2025, month: 1, day: 1) // UT1
let anchor = try Ayanamsa(.lahiri, anchorMode: .referenceJ2000)
let zodiac = Zodiac.sidereal(anchor) // mean equinox, no longitude nutation
let observer = try Observer(latitude: 45, longitude: 0)

let bodies = try eph.positions([.sun, .moon, .mars], at: t, zodiac: zodiac)
let chart = try t.angles(latitude: observer.latitude,
                         longitude: observer.longitude, zodiac: zodiac)
let cusps = chart.wholeSignCusps
let orientation = t.earthOrientation()
print(orientation.meanObliquity, orientation.trueObliquity,
      orientation.nutationLongitude, orientation.nutationObliquity)

let year = try eph.riseSetSeries(.sun, start: t.ut, days: 365, at: observer)
let height = try eph.eventAltitude(.sun, at: t, observer: observer)
print(height.center, height.semidiameter, height.clearance)
let next = try eph.nextSolarEclipse(after: t, windowDays: 730)
```

`center` is the **geometric topocentric centre altitude**. `semidiameter` is
the selected limb correction (zero for centre-disc mode). `clearance` is
centre plus selected limb minus the event threshold, including the selected
refraction/horizon convention. Zero clearance defines an event. Clearance is
not the body's altitude, and centre altitude is not a refracted visual height.
The same fields are available for the Moon, including topocentric parallax.

The ordinary solar batch predicts from spherical hour angles and up to six
preceding days, then evaluates full apparent geometry at every root step.
It freezes neither the Earth state nor the orientation matrix. In 1.1.1 there is no latitude cutoff: every day's root evaluations must have
|cos(H₀)| < 0.9 and a correctly signed altitude rate above 0.0005°/s.
It also requires centre event thresholds within ±2°, strong, well-separated
crossings at least ten minutes from a window edge, and the built-in default
or constant ΔT models with the standard observer ellipsoid, rotation rate
and solar radius. Other cases use the existing scan. This keeps ill-conditioned, grazing and unusual windows on the established search.
Select `EventOptions(searchStrategy: .scan)` / `EventOptions(search_strategy="scan")`
for the original batch search. Numerical batch-root changes below the configured
microsecond tolerance are reported in [M7 results](M7-REPORT.md); published
scalar-key outputs are checked bit for bit against 1.0.

## Semantic differences to handle

| Choice | Required adapter behaviour | Measured size / significance |
| --- | --- | --- |
| Four event statuses | Handle `event`, `always_above`, `always_below`, and `no_event` with `opposite_event_only` or `tangency`. “Always” requires no crossing of any kind. | The Vostok moonrise 1.86 days into a two-day window is real; a reference search-span limit had labelled it circumpolar. Status is not just a timing tolerance. |
| Node distance | Treat node outputs as directions; distance and radial rate are zero. | Some engines report the Moon's distance instead. There is no physical node range to preserve. |
| Sidereal equinox | Default is mean-equinox longitude minus ayanamsa for bodies and angles. Choose apparent explicitly if required. | Up to 12.4″ for bodies and 9.7″ for Ascendant/MC compared with including longitude nutation. |
| Coverage | Handle typed coverage errors; package the required date range and probe margins. | No analytic substitution. DE440s covers the years 1850 to 2149; the full release gate also needs older project JPL keys at 1800/2200. |
| Rise/set physics | Match limb, horizon, pressure, temperature and refraction before comparing times. | Integration sunrise moved 4–6 s; earlier supplied comparisons reach 7.6 s with differing Bennett-type refraction, about 0.13 s in vacuum. Upper limb plus refraction versus centre/vacuum differs by minutes. |
| Vector `model` field | `conventions.model` is reserved for an actual ΔT selector, not the name of an oracle. Put descriptions in `source.reference`; use `delta_t_model` for explicit physics. | The earlier integration file was rejected because it used this reserved field as metadata. The runner now names the field and remedy in its error; the complete gate exits nonzero and counts uncompleted rows. |

For example, a position comparison convention can contain
`"delta_t_model": {"kind": "constant", "seconds": 69.0}` while provenance lives
under `source.reference`. Do not drop an invalid row or turn a malformed selector
into a default. The older pinned ΔT diagnostic file has a documented, file-specific
adaptation in the release gate; that is not a general metadata escape hatch.

## What the first migration changed

The maintainer's integration compared **seven real charts**. These are reported
application measurements; the underlying chart inputs and downstream source
were not supplied or inspected, so this repository does not claim a local
reproduction of the application-level results.

| Output in those seven charts | Observed migration result |
| --- | --- |
| Sign, nakshatra, pada, house, lord, yoga and dosha | No changes |
| Dasha sub-period calendar-date labels | 651 moved by exactly one day in absolute value; the direction was not specified |
| Sunrise | Moved 4–6 seconds |
| Displayed planetary degrees | At most 1 arcsecond |
| Displayed true node | Up to 7 arcseconds |

A migration therefore preserves the discrete chart classifications in this
sample while still changing visible date labels and small numeric outputs.
Keep those as separate acceptance checks. A one-day dasha date-label change
is a downstream application observation, not a one-day ephemeris timing error;
the report does not identify its cause. Preserve the application's explicit
calendar, time-zone and rounding policies when investigating those labels.
The code example above demonstrates the adapter calls; it is not one of the
seven undisclosed chart inputs.

## Performance expectations

First like-for-like integration measurement, native Swift wrappers/engines,
release build, single thread on Apple silicon (maintainer supplied):

| Operation | Replaced library | Nirayana 1.0 | Ratio |
| --- | ---: | ---: | --- |
| 10 bodies × 365 instants, sidereal | 43.9 ms | 39.3 ms | 0.9× |
| Sunrise + sunset × 365 days | 27.3 ms | 692.7 ms | 25.4× slower |
| Ascendant × 365 instants | 1.5 ms | 9.6 ms | 6.6× slower |

M7 targets the second row through the paired solar batch. [Local before/after
measurements](M7-REPORT.md) use a documented location and the unchanged full
altitude model. They are not a rerun of the excluded library. Charts remain
unoptimized: their year-scale absolute cost is only about 10 ms.

Always benchmark **release** builds. The integration saw debug-build ratios
of 70× for rise/set and 4.6× for positions because its C dependency remained
optimized while the Swift engine did not. Those numbers do not describe
production performance. The original 100,000 positions/s series goal is
closed as **measured, not met**: the real many-body sidereal workload already
reached parity, so M7 makes no position-model or throughput optimization.
