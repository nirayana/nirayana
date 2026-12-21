# Specification

## Foundation and M2 scope

Calendar conversion, pluggable delta T, UT1 to TT to TDB, immutable SPK type 2/3
reading, lossless coefficient subsetting, validation and repository controls.
M2 adds apparent positions, rates, nodes and parameterized ayanamsas.
The sections below retain the milestone-by-milestone specifications; M5 now adds eclipses.

## Algorithm sources (recorded before implementation)

- NAIF [SPK Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/spk.html), types 2 and 3.
- NAIF [DAF Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/daf.html), binary layout.
- Meeus, Astronomical Algorithms, chapters 7 and 10 (calendar/time definitions).
- Stephenson, Morrison and Hohenkerk (2016), doi:10.1098/rspa.2016.0404,
  and Addendum 2020, doi:10.1098/rspa.2020.0776; official coefficient data
  is pinned and attributed in TIME.md and PROVENANCE-TIME.md.
- ERFA 2.0.1, pinned and vendored from its official release. Geocentric
  eraDtdb supplies TDB minus TT. UT input is UT1; no leap-second conversion.
- JPL DE440 testpo.440 supplies independent state validation.

## Open conventions

M5 defaults to the canon's Danjon lunar enlargement, centre-of-mass lunar
positions, and explicit eclipse radii. Chauvenet, radii, mean lunar shadow
factors, solar Earth flattening and small centre offsets remain parameters.
The smooth solar limb and circular lunar shadow approximations are stated
below; no atmosphere or terrain fit is inferred from another implementation.

M4 event defaults are upper limb, Bennett at the apparent horizon, 1010 hPa,
10°C, sea-level observer, zero horizon altitude and no geometric dip. The app
must choose these explicitly; pressure zero means vacuum under the fixed model.
The elevation pressure model is opt-in, and a fixed 34-arcminute correction is
available for published-table comparisons. Horizon continuation below −1°,
nominal radii, dip geometry and grazing/time tolerances are project conventions
with public overrides, specified in [RISE-SET.md](RISE-SET.md). No M4 convention
choice blocks this implementation. External reference defaults have not been
silently adopted.

- Calendar is explicitly Gregorian or proleptic Julian, with astronomical year
  numbering. A single binary64 Julian day cannot encode every decimal hour
  exactly; the implementation must document its precision and preserve split
  representations where required.
- Future delta T is model-dependent. Historical spline joins, observed-table
  range and extrapolation must be explicit and sourced.
- Published ΔT tables are used as fitted (tidal acceleration −25.85
  arcsec/century²) with no adjustment for the ephemeris in use. DE440's own
  value is −25.936 arcsec/century². An optional, explicitly selected adjustment
  remains a future model option; the default stays as published. The reported
  effect and reference-key metadata are documented in [TIME.md](TIME.md).
- State vectors use J2000 axes, kilometres and kilometres per second, with TDB
  seconds from JD 2451545.0. Type 3 velocity polynomials are authoritative.
- Boundary records follow the later interval, with the final endpoint evaluated
  on the final record. Segment priority follows reverse file order.
- Unsupported formats, missing paths, invalid dates and out-of-range requests
  produce typed errors, never silent alternate models.
- Planet centre versus barycentre, ayanamsa epoch values, refraction constants
  and eclipse shadow enlargement are explicit parameters in M4 and M5.

## Detailed normative specifications

The following documents are part of this specification:

- [Calendar and time](TIME.md): split dates, delta T, UT1/TT/TDB and joins.
- [SPK evaluation](SPK.md): DAF parsing, Clenshaw order and state composition.
- [Data tools](DATA.md): pinned downloads, coefficient-preserving subsets and JPL validation.
- [Shared vectors](VECTORS.md): exact field contracts and tolerances for every milestone.

## Foundation API

`Ephemeris` is an immutable file snapshot holding an `SPK`. Its M1 `state`
method takes NAIF target and center IDs and an `Instant`; it computes TDB
seconds as `((day_number - 2451545) - 0.5) * 86400 + hour * 3600` and returns
geometric J2000-axis position in km and velocity in km/s. The low-level `SPK`
accepts TDB seconds directly. Input UT1, calendar, time-model and I/O errors are
explicit. M2 adds the spherical API specified in POSITIONS.md.

## Validation model selection

Time and delta T vectors select a model using the explicit contract in
[VECTORS.md](VECTORS.md). Position vectors construct an `Instant` with the
per-row `ConstantDeltaT` when `delta_t_model.kind` is `constant`; the default
model must not override this value. Position and ayanamsa runners evaluate the M2 public API with those explicit
per-row conventions.
The historical model remains the revised 2020 table, not the original 2016
coefficient edition; see [the source audit](DELTA-T-AUDIT.md).


## M2 equations, citations and open conventions

[POSITIONS.md](POSITIONS.md) is normative and was recorded before M2 code. It
specifies every correction, output frame, speed derivative and node equation,
with the source of each. Its open-convention table defines the defaults for
planet center/barycenter, ayanamsa nutation, light-time convergence, solar
self/lunar deflection and the true node's osculating plane. Historical ayanamsa
anchors that could not be verified remain required parameters.

### M2 validation follow-up conventions

- Mean node retains the IERS Conventions (2003), Simon et al. (1994)
  polynomial in ERFA `faom03`, rather than the classical Meeus/ELP edition.
  Default true-equinox output includes IAU 2000A nutation in longitude via
  the frame rotation. Retaining a documented IERS fundamental argument keeps
  the model tied to its published source; it is not fitted to another model.
  The maintainer authorized a 0.5 arcsec mean-node longitude bound after
  reporting a 0.31 arcsec maximum reference difference.
- Heliocentric origin is the Sun's center (NAIF 10) at reception TDB time t.
  Relative position is `X(t-tau)-S(t)`, with light time solved from that range.
  Aberration uses the Sun's barycentric velocity at t; no Earth velocity is
  used. Solar self-deflection and the solar-center potential term are omitted.
  Output orientation uses reception TT. This is a moving solar observer
  convention, with the source retarded but the observer held at reception.
- Both nodes denote directions: distance and distance speed are exactly zero.
  They do not inherit the Moon's range. External node keys may omit radial
  fields, as the position runner already permits.
- The optional `reference_j2000` ayanamsa anchor mode is **fitted to a
  reference implementation at J2000, not published**. These are compatibility
  fits carrying the reference's definitional choices, including precession
  handling; they are not independent historical derivations. A future sourced
  published definition takes priority as the primary path, with these fits
  retained only as compatibility mode. See [anchor provenance and supplied
  precision](AYANAMSA-ANCHORS.md). Default `explicit` mode still requires both
  epoch and value; it never silently selects a compatibility fit.

### Ayanamsa compatibility API

Python `Ayanamsa(name, anchor_mode="reference_j2000")` and Swift
`Ayanamsa(name, anchorMode: .referenceJ2000)` select the recorded fit at
JD 2451545.0 TT, mean of date, without nutation by default. Explicit epoch/value
arguments cannot be combined with this mode. The stored `anchor_mode` /
`anchorMode` identifies the choice and `provenance` exposes the exact wording
"fitted to a reference implementation at J2000, not published".
Optional nutation still adds the current-epoch longitude nutation as specified
in POSITIONS.md; it does not alter the fitted mean anchor. Tropical has no
fitted mode. Both vector runners accept `anchor_mode` in the ayanamsa input or
sidereal zodiac object; existing explicit-anchor rows remain valid.

### Batch evaluation contract

`positions(bodies, at, ...)` returns results in input body order, including
duplicates. `position_series(body, instants, ...)` returns results in instant
order (Swift: `positions(_:at:zodiac:options:)` and
`positionSeries(_:at:zodiac:options:)`). Empty inputs return empty arrays.
Options and zodiac are common to a batch; errors abort the call, without
partial results. These APIs use the same equations and operation order as
scalar `position`.

Each many-body call prepares immutable reception and two speed-sample
contexts. Each context shares the output matrix, observer state, solar state,
aberration factors and zodiac offset across bodies; the mean ecliptic matrix
is prepared only when nodes occur. Target emission states remain specific to
each body and light-time iteration. Series evaluation validates common options
once but computes fresh contexts for each distinct input instant; it does not
approximate frame or state evolution. No global mutable cache is introduced.

## M3 scope and open conventions

[ANGLES.md](ANGLES.md) is normative and recorded before M3 code. It defines
IAU 2006/2000A GMST/GAST with separate split UT1 and TT; east-positive local
longitude; true obliquity; vector-derived quadrant selection; upper-meridian
MC; strictly rising Ascendant; typed pole/tangency errors; whole-sign cusps;
and sidereal subtraction that leaves ARMC unchanged. Latitude defines the
local zenith without polar motion or deflection-of-vertical corrections.
No other house system, rise/set or refraction is added. The reporting split
at absolute latitude 66 degrees and 64*2^-52 singularity guard are explicit
project conventions. M2 series throughput stays deferred to M6.


With local GAST theta, latitude phi and true obliquity epsilon, form
x = −(cos(epsilon) cos(phi) sin(theta) + sin(epsilon) sin(phi)),
y = cos(phi) cos(theta). These are the ecliptic components of the horizon
intersection. Select the sign for which
−x sin(theta) + y cos(epsilon) cos(theta) > 0 (strictly eastward/rising),
then Ascendant = wrap360(atan2(y,x)). MC =
wrap360(atan2(sin(theta), cos(epsilon) cos(theta))), choosing hour angle zero,
not the lower-meridian IC. ARMC = 15 times local GAST in hours.

At exactly ±90°, return `AngleError.polarLocation` / `PolarLocationError`.
Through ±89° the Ascendant is defined except at coincidence/tangency: if
sqrt(x²+y²) <= 64*2^-52 or the absolute east projection is <= that guard times
the length, return `undefinedAscendant` / `UndefinedAscendantError`.
Crossing a polar tangency can move the strictly rising branch by 180°; no
continuity is fabricated. At circumpolar configurations MC and Ascendant may
share a sign; cusp k remains wrap360(30 floor(finalAscendant/30) + 30k),
k=0..11. Cusp 10 is not forced to MC. For sidereal output select the equinox
as specified in the follow-up below, then subtract the ayanamsa from
Ascendant and MC before forming cusps; ARMC is unaffected.

True obliquity is ERFA `obl06(TT)` + `nut06a(TT).deps`. Nutation also enters
GAST through the full equation of the origins; no extra longitude-nutation
term is added to chart angles. The ayanamsa's optional nutation remains its
explicit independent convention. East longitude is normalized modulo 360.
The fixed numerical guard and absence of polar-motion/vertical-deflection
corrections are documented defaults; no M3 convention decision is blocked.


### M3 validation follow-up: sidereal output convention

Recorded before the follow-up implementation: sidereal output defaults to
`mean_equinox`; `apparent` explicitly preserves the previous behavior.
Swift uses `Zodiac.sidereal(definition, convention: .meanEquinox)`; Python
uses `Sidereal(definition, convention='mean_equinox')`. A bare Python Ayanamsa
selects the new default. Zodiac vector objects accept `convention` with the
same strings. This is separate from the ayanamsa definition/anchor itself.

For positions, the default selects the mean-of-date output matrix before
subtracting the ayanamsa, overriding a requested true-of-date equinox only
for sidereal output. Explicit mean-of-date and disabled-precession/nutation
(J2000) options remain effective. Equatorial output uses the mean equatorial
matrix under the same rule. The apparent option preserves the caller's frame
and equinox. Every speed sample applies the same convention.

For angles, retain GAST, true obliquity, eastern rising branch and upper MC.
In mean-equinox sidereal mode subtract IAU 2000A longitude nutation dpsi from
the resulting ecliptic longitudes, then subtract the ayanamsa. Do not replace
GAST with GMST or recompute a different horizon intersection. ARMC remains
local GAST. Compute cusps from the final sidereal Ascendant. The default
ayanamsa excludes nutation; an explicitly nutated ayanamsa is still subtracted
as requested and introduces its own extra offset. Tropical outputs and the
public ayanamsa values do not change.

Longitude continues to accept any finite number and normalize modulo 360,
so 400 degrees is identical to 40 degrees; this is deliberate in both angle
and sidereal-time APIs. Non-finite longitudes still produce typed errors.
The supplied error key expecting rejection of 400 degrees conflicts with
this permitted, now prominently documented convention and must be reported
separately without changing the supplied file.


## M4 rise/set and coverage (recorded before implementation)

[RISE-SET.md](RISE-SET.md) specifies the topocentric geometry, atmosphere,
window boundaries, grazing search and four distinct outcomes. The maintainer
explicitly requires `no_event` with `opposite_event_only` or `tangency` reason.
`always_above` and `always_below` require no crossing of either direction and
no tangency throughout the window; they do not merely mean the requested
event was absent. The external reference conflates “no event found” and
“circumpolar” in one return code. This known downstream ambiguity is not
reproduced. Eclipse searches are specified separately under M5 below.

Kernel coverage is enforced before positions (including polynomial nodes),
Cartesian states and event windows; batch calls share the same policy.
**Corrected by the M4 validation follow-up:** angles and sidereal time are
kernel-independent in all standalone and Ephemeris APIs and remain computable
outside the opened kernel or full DE440 interval. Their mathematical/model
limitations and typed polar/invalid-input errors still apply. Calendar,
time-scale and standalone ayanamsa mathematics are also kernel-independent. There
is no analytic planetary fallback anywhere. A coverage error includes the
supported Gregorian TDB date range and JD bounds; UT1 limits depend on ΔT.

Native closed TDB coverage and exact file sizes, read from verified kernels:

| Kernel | Start TDB (Gregorian, 00:00) | End TDB (Gregorian, 00:00) | Bytes |
| --- | --- | --- | ---: |
| DE440s | 1849-12-26 (JD 2396752.5) | 2150-01-22 (JD 2506352.5) | 32,726,016 |
| DE440 | 1549-12-31 (JD 2287184.5) | 2650-01-25 (JD 2688976.5) | 119,799,808 |
| DE440 subset | 1800-01-01 (JD 2378496.5) | 2200-01-01 (JD 2524593.5) | 43,544,576 |
| CI subset | 1990-01-01 (JD 2447892.5) | 2030-01-01 (JD 2462502.5) | 4,360,192 |

Light-time emission epochs, speed samples and event-search derivative probes
must also lie in coverage. Consequently a native endpoint does not promise
an apparent/rate result exactly at that boundary. No clipping or fallback is
performed. For generic segmented kernels, supported intervals are the
intersection of per-target interval unions; gaps stay unsupported. Search
windows must fit within a single supported interval, not just its envelope.

The option-effect study will record actual event-time differences for Sun and
Moon at latitude 0°, 45° and 60° at equinox and solstice epochs, one option at
a time: limb/center, no/Bennett refraction, pressure, temperature, horizon,
elevation alone, geometric dip and an explicit elevation-pressure model.
Equations and measurement protocol are fixed before production code; measured
results will be inserted here after running the implementation and independent
checks, rather than presenting estimates as measurements.

### Measured M4 option effects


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

The complete reproducible study is `tools/event_options.py`. The numerical-control changes move events by less than 0.001 s in this study; they are not substitutes for physical convention choices. Mandatory lunar parallax is never disabled by an event option. Independent topocentric JPL keys cover it.

## M4 validation follow-up (specified before implementation)

The maintainer reports 348 external status checks, 172 timed events and two
retests. All four statuses and both no-event reasons pass. Two supplied keys
were wrong: the reference's shorter internal search span hid a real Vostok
Moonrise 1.86 days into the requested two-day window. Direct altitude sampling
supports Nirayana's result. This is recorded as a maintainer finding, alongside
the earlier tidal-rescaling and future-sidereal-time findings, not as a new
inspection of the excluded implementation.

The earlier M4 coverage policy for angles is superseded: angles and sidereal
time are kernel-independent calculations of Earth orientation and horizon
geometry. Both standalone and Ephemeris wrappers must work outside the opened
kernel's coverage, subject to their mathematical/model limitations and typed
polar/invalid-input errors. Positions (including nodes), Cartesian states and
Sun/Moon events retain typed kernel coverage errors. No ephemeris fallback is
introduced by allowing kernel-independent calculations.

Event vector conventions gain finite, nonnegative `absolute_tolerance_seconds`
and `absolute_tolerance_arcsec`, defaulting independently to 2. The former
applies below absolute latitude 60 degrees; the latter applies to defining
altitude residuals at/above 60 degrees. Status and reason remain exact. These
fields affect validation only and are not physical event options.

Nirayana retains the explicitly documented Bennett apparent-altitude formula
in RISE-SET.md, with pressure/temperature scaling, horizon evaluation and
clamped continuation. The maintainer describes the reference as using an
extended Bennett-type formula; its coefficients and continuation were not
provided or inspected. Therefore this is a documented convention difference,
not a claim to have identified every extension. Reported event differences
are up to 7.6 seconds with refraction and 0.13 seconds without it; reported
station-date agreement is 15.2 seconds. Keep these separate from newly measured
results on the supplied files, which must remain byte-identical.

Performance follow-up will count actual full geometry evaluations, share fixed
observer geometry within a search, reuse one exact orientation matrix for
sidereal time, the site transform and apparent output at each epoch, and use a
safeguarded bracket refinement with exact-value reuse. These are exact-model
optimizations: no frozen daily Sun position or inter-day interpolation, no
change to the default atmospheric convention, and no global mutable cache.
The full daily geometry cannot be reused unchanged as the Sun and Moon move;
any remaining cost and measured annual latency will be reported explicitly.

## M5 eclipse conventions (implementation contract)

M5 searches DE440 shadow geometry, never a short eclipse series or a catalogue
lookup. The primary validation authority is Espenak and Meeus's NASA Five
Millennium solar and lunar canons, via their published century catalogues.
Every accuracy comparison uses **TT** (the catalogues' TD), with exact counts
and types and a 60-second time tolerance. UT1 remains the public input scale;
results contain an Instant exposing both UT1 and TT. Search computations use
TT, so changing ΔT changes the UT1 label, not eclipse geometry.

Solar greatest eclipse minimizes the squared distance from Earth's centre to
the Moon–Sun shadow axis. Lunar maximum minimizes the squared distance from
the Moon's centre to the anti-solar axis through Earth's centre. Conjunction
only brackets candidates; it is not returned as greatest eclipse.

Defaults: Sun radius 696000 km; Earth equatorial radius 6378.137 km; flattening
1/298.257223563; Moon radius 0.2725076 Earth equatorial radii for penumbral and
lunar geometry, and 0.2722810 for the solar umbra. The two lunar radii follow
NASA's published eclipse-prediction convention; both are explicit parameters.
These are eclipse-specific conventions, separate from the M4 limb radii.
The Moon's centre of mass is used, as in the canons. No empirical centre-of-
figure shift or lunar terrain model is included; callers may explicitly supply
longitude/latitude centre offsets in arcseconds (mean ecliptic of date).
The solar shadow intersects an oblate ellipsoid; flattening=0 selects a sphere.
For lunar eclipses the circular mean shadow approximation below is explicit,
not a claim to propagate an elliptical atmosphere or resolve lunar topography.

The default lunar enlargement is **Danjon**, matching NASA's lunar canon.
With lunar horizontal parallax Pm, solar horizontal parallax Ps, and solar
semidiameter Ss, its published prescription is Rp=1.01 Pm+Ss+Ps and
Ru=1.01 Pm−Ss+Ps. The rounded 1.01 combines the 1/85 enlargement and mean
oblateness correction. Chauvenet instead uses 1.02(0.998340 Pm±Ss+Ps).
Both coefficients are explicit options, including the mean-radius factor;
selecting a spherical solar Earth does not silently change the published lunar
shadow factors. Disc overlap determines penumbral/partial/total. Equal edges
are treated as contact, with zero magnitude, not silently moved by an epsilon.
NASA documents absent Danjon penumbrals in 1864, 1872, 1882, 1951, 2016 and
2042 that Chauvenet includes; 1856 total/partial and 1900, 1988, 2042
partial/penumbral transitions also require regression coverage.

The search samples syzygy geometry on an absolute TT grid (default two days,
maximum two days), resolves every new and full Moon independently, then
refines the appropriate shadow-distance extremum. It makes no season or
one-eclipse-per-month assumption. Refinement uses a bracketed derivative and
an explicit time tolerance; exact numerical limits and boundary handling are
recorded with the implementation below. Results are deterministic across
search windows, ordered, and use the interval (start,end]. Repeated next-after
calls must advance. Unsupported kernel dates or required internal probes raise
the existing typed coverage error; there is no analytic fallback.

A solar hybrid requires both signs of the umbral cone radius on the illuminated
Earth intersection over the central track, including entry and exit. Classifying
only at greatest eclipse is forbidden. Near grazing cases where the axis
misses Earth must still check whether the finite umbra intersects Earth.

Sources: [NASA solar coordinates](https://eclipse.gsfc.nasa.gov/SEcat5/ephemeris.html),
[NASA solar definitions](https://eclipse.gsfc.nasa.gov/SEcat5/SEcatalog.html),
[NASA lunar shadow enlargement](https://eclipse.gsfc.nasa.gov/LEcat5/shadow.html),
[NASA radius conventions](https://eclipse.gsfc.nasa.gov/SEmono/reference/explain.html).
Open conventions: published circular lunar shadows versus a physical atmosphere;
eclipse-specific radii and centre offsets; DE440 versus the canon's VSOP87/ELP
coordinates. Gamma/magnitude, if exposed, are informational, not accuracy gates.

M5 numerical details: apparent geocentric DE440 directions (iterated light
travel time and ERFA aberration; solar deflection disabled) are placed in the
mean equator of date. A common orthogonal rotation preserves the axis distance.
Sun–Moon external/internal tangent cone slopes use sin(alpha)=(Rs±Rm)/D;
cone radius at axial distance t is (Rm±t sin(alpha))/cos(alpha). Solar
classification uses the oblate Earth quadratic for central intersections and
the radial projected-ellipse limb for noncentral disc overlap. This smooth
limb treatment does not include terrain. The central track is bounded by the
quadratic discriminant's zeros. Both ends, eight interior subdivisions, and
bracketed extrema of the signed cone radius test annular and total portions.
An explicit conservative 100-km cone-radius margin bypasses this work only for
unambiguous central events. The 1986-10-03 hybrid exercises the tiny-cone case.

The two-day absolute grid uses geometric ecliptic syzygies only to bracket;
60-second syzygy refinement and a conservative 20000-km axis-distance filter
precede full apparent geometry. The squared-distance derivative uses symmetric
10-second samples and bisection to 0.001 s (option range 0.0001..0.01 s).
Returned TT is rounded to a canonical 0.01 s, independent of the query window;
`Instant.from_tt` / `Instant(tt:deltaT:)` preserves that split TT exactly while
inverting the selected ΔT model for the UT1 label. Searches pad by two days
and bound internal sampling to supported coverage. The requested interval
must remain at least 1000 s inside the native kernel endpoints; required
additional cone/contact probes still throw coverage errors if unsupported.
No part of the requested interval is silently omitted. Full-kernel validation
also checks the canon for any entries in this unsearchable boundary margin.
The default scalar next search freezes the supplied Instant's ΔT unless an
explicit model is passed, as in M4. Enumeration defaults to the published ΔT
model at each result; its input endpoints already carry their TT conversion.

The adopted 696000-km solar radius is an explicit rounded legacy convention,
not an assertion that all NASA publications use identical radii. NASA's
[1986 Besselian table](https://eclipse.gsfc.nasa.gov/SEbeselm/SEbeselm1951/SE1986Oct03Hbeselm.html)
uses penumbral k=0.272488, while the earlier bulletin convention cited above
uses 0.2725076. The current default retains the latter with an explicit radius
override; umbral k=0.272281 agrees in both. Enumeration comparisons report the
actual selected values. All first-party eclipse code is original vector
geometry, not an adaptation of NASA prediction code.

## M6 release contract (recorded before implementation)

The M6 branch starts from merged main. Profile the complete default apparent
pipeline before changing it: all three rate epochs, time construction, frame
orientation, light-time, aberration, deflection and SPK evaluation remain in
the reported workload. Any optimized path must preserve documented accuracy,
thread safety and parallel Swift/Python algorithms; diagnostic bypass timings
are never presented as production throughput. Report misses against 100000/s.

One release-gate command inventories every vector file, verifies a pinned
manifest, rejects missing files and unknown functions, evaluates independent
truth and reference sets with explicit documented convention profiles, and
prints counts, maxima, P99 and failures by function. Rates and analytic parity
already designated informational stay visibly informational, never silently
passed. Full-range coverage and any CI subset limitation must be explicit.
The M4 reference-only refraction profile remains 10 s / 60 arcsec; baseline
published tolerances are unchanged. New files cannot disappear through a fixed
allowlist. M5 reference eclipse times are TT with the supplied clock model.

Packaging checks include iOS arm64 device and simulator, Swift 6 concurrency,
local Python wheel installation, immutable Ephemeris storage accounting and
all final workload benchmarks. Build artifacts stay outside the repository;
no registry upload, release publication, PR merge or tag push is authorized.
The release tag must identify main and may be pushed only with explicit
maintainer confirmation. The release report must state its exact prepared
commit and distinguish it from any unmerged M6 work.

### M6 measured profile and exact SPK work reduction

A five-second macOS sampling profile of 300000 default lunar position calls,
including full rates, identifies IAU 2000A nutation and repeated SPK path/record
work as dominant costs. Controlled baseline timings independently measure
about 0.711 s per 10000 default lunar positions versus 0.381 s with the frame
stage disabled; the disabled-frame number is diagnostic only.

The first optimization preserves every floating-point operation in the
Clenshaw recurrence and apparent model: pre-index immutable segments by target
at open time; choose the last covering segment from that target's list instead
of constructing an all-target active dictionary per state; and skip only the
redundant membership check for segments selected internally from that index.
Public segment evaluation retains membership validation. Swift reads a whole
coefficient record under one Data buffer access, matching Python's existing
single struct-unpack operation. No interpolation, reduced nutation series,
shared mutable cache or accuracy mode is introduced. Memory grows only by a
small immutable segment index, not a second kernel coefficient store.

### M6 release coverage and comparison profiles

PR checks remain offline with the committed subset and explicitly label
omitted dates. A complete release pass requires zero omitted rows. The
maintainer requested DE440s for release CI, based on the supplied files'
coverage. Inventory audit also found 190 rows at 1800/2200 in the older
project-generated JPL `positions-horizons-full.jsonl`, which requires full
DE440. A selected short kernel must report that need and fail; no implicit
fallback is permitted. To keep every existing key, the completed release
gate explicitly selects full DE440 for main and pre-tag CI, while PR CI
remains offline. Explicit DE440s runs fail with the 190-row coverage report.

The public release withholds 12 comparison files pending redistribution clearance.
All 10 public files and 2,807 rows run locally with an explicitly selected, hash-
verified full DE440. Existing accepted model differences are visible profiles
rather than rewritten input data: refracted M4 comparisons 10 s / 60″;
heliocentric M2 pipeline regression bound 0.7″; supplied reference rates and
analytic parity informational; historical/future ΔT diagnostics informational;
and the one 400° input discrepancy remains visible beside an enforced 40°
normalization invariant. Primary truth bounds remain unchanged. Any unknown
function or non-finite result fails even in an informational profile.

## M7 adoption and event performance contract (before implementation)

Start from released 1.0.0, main 2b37a32. Preserve physical altitude, correction,
refraction, coverage, window and four-status semantics; report every numerical
movement against a saved pre-change run. Profile complete paired annual Sun
rise/set before optimization, target 50 ms in release Swift. Any ordinary-
latitude fast path must retain the current search for polar, grazing, lunar
or unsupported geometry and options. An analytic hour-angle prediction may
seed a fully apparent root; freezing orientation or Earth state must not
silently replace the existing altitude function. Keep the accurate default.

Expose mean/true obliquity and longitude/obliquity nutation at an Instant using
the already pinned ERFA IAU 2006/2000A model, in degrees without a kernel.
Support longer next-eclipse searches without silently truncating coverage.
Whole-sign cusps and eventAltitude are already public; add clear consumer
examples and regression coverage rather than a conflicting second API.
Document the reserved vector model selector and migration measurements as
maintainer reports, not locally reproduced measurements of excluded software.
No position-model changes, house systems, stars, asteroids, merges or publishing.

M7 fast-search candidate: Sun only, |latitude| ≤ 60°, geometric event-centre
threshold within ±2°, ordinary disc radius, standard/default or constant ΔT,
and one-day windows. Analytic hour angles seed full apparent altitude Newton
refinement; consecutive series days extrapolate the prior two event offsets.
Accept only well-separated crossings away from the window endpoints, with
strong nonzero altitude slope; otherwise use the existing extremum/bracket
search. Polar/grazing/lunar/custom-model cases retain the scan. No daily
frozen Earth state or frame matrix enters the accepted root. Expose a scan
strategy for repeatability and direct regression comparison. Root movement,
even below the existing microsecond tolerance, must be disclosed.

The first solar candidate measured about 67 ms/year. Its fully apparent roots
converged in 6–8 altitude evaluations per paired day, versus 33,039 annual
baseline evaluations. Refine the seed only: up to four preceding days allow
cubic extrapolation of event offsets, with the same full-geometry convergence
check. A secant slope from two full evaluations can replace the approximate
rotation slope during refinement; the accepted residual bound is unchanged.
These predictions never substitute for an evaluated event altitude.

Measured cubic seeds reduce the annual count to 2,111 full altitude calls but
still take about 55 ms. Extend the prediction history to six days (fifth-degree
forward extrapolation); prediction order only changes the initial guess, and
all accepted roots retain the same full-model residual test and scan fallback.

Release decision: retain the exact 1.0 scalar nextRise/nextSet search. Apply
prediction only inside the existing paired riseSetSeries API; this is the
annual workload being optimized. Published scalar vector outputs therefore
retain their original search and bit pattern. Batch roots can move below the
configured time tolerance and must be reported; searchStrategy=scan restores
the original batch algorithm too. The sub-50-ms claim is explicitly for the
paired ordinary-latitude series, not a loop of independent scalar calls.

The predictive eligibility check also requires the standard observer ellipsoid,
rotation rate and solar radius. Public overrides remain supported by the scan;
nonphysical or unusually scaled geometry must not inherit the ordinary-Sun
monotonicity assumption. This changes no default prediction or root arithmetic.

## 1.1.1 per-day solar conditioning (before implementation)

Replace the fixed 60-degree latitude gate with a condition evaluated from the
current day's full apparent geometry, including when prior-day seeds exist.
At every prediction/refinement sample let h0 be the effective centre threshold,
phi the observer latitude and delta the apparent topocentric declination.
Require finite C = (sin(h0)-sin(phi)sin(delta))/(cos(phi)cos(delta)) with |C| < 0.9.
This keeps the hour-angle solution at least acos(0.9) = 25.84 degrees away
from either meridian, where the crossing degenerates into a tangent. Also
retain the correctly signed altitude rotation rate strictly above 0.0005
degrees/second (1.8 degrees/hour). The dimensionless condition alone cannot
ensure a strong crossing when the daily altitude amplitude is small; the
rate bound supplies that second check. Neither bound is a latitude switch.

Apply both checks to freshly computed geometry at every root iteration; a
successful seed from yesterday must never bypass today's conditioning. Both
roots must satisfy all existing full-model refinement, time-window and
separation checks. In doubt, discard the prediction and run the unchanged
careful search for the entire day. Scalar calls, lunar searches, custom
geometric constants/clocks and the four-status classifier remain unchanged.
No atmosphere, kernel, time model, root tolerance or vector profile changes.

Record released 1.1.0 before/after timings and split-time/status snapshots for
Agra (27.15 N, 78.0081 E), Reykjavik (64.1466 N, 21.9426 W), Tromso (69.6492 N,
18.9553 E), and 55..70 N in 2.5-degree steps at longitude 0. These coordinates
are explicit benchmark inputs, not a reproduction of undisclosed application
settings. Use 2025, default options and full DE440. Audit additional polar
and southern cases against the careful search and preserve the existing
Vostok/Reykjavik regressions. Published keys/canons get a separate unchanged-
input snapshot comparison; disclose any numerical movement in either audit.

Benchmark window control: also measure the three cities using local mean
midnight, defined as UT midnight minus longitude/15 hours, with fixed 86400-s
windows (no inferred legal timezone/DST). The UT-midnight Agra baseline is
slower because some sunrises enter the existing 600-s endpoint guard; this is
not a latitude failure. Report both choices; do not change that guard or
silently switch windows to manufacture a comparison to the downstream app.
