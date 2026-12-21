# M4 rise and set specification

Recorded before implementation, following the maintainer's four-status
clarification. This is Sun/Moon event geometry only, without M5 eclipses.

## Sources

- Existing DE440 apparent pipeline and IAU 2006/2000A ERFA orientation;
  IERS Conventions 2010 chapter 5, as documented for M2/M3.
- [NGA WGS 84 defining parameters](https://earth-info.nga.mil/?action=wgs84&dir=wgs84):
  a=6378137 m, f=1/298.257223563, rotation rate 7.292115e-5 rad/s.
- [IAU 2015 Resolution B3](https://www.iau.org/static/resolutions/IAU2015_English.pdf):
  nominal solar radius 695700 km. [NAIF PCK00011](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc):
  lunar mean radius 1737.4 km. Both event radii are public parameters.
- Bennett (1982), *The Calculation of Astronomical Refraction in Marine
  Navigation*, [doi:10.1017/S0373463300022037](https://doi.org/10.1017/S0373463300022037),
  and Meeus, *Astronomical Algorithms*, chapter on atmospheric refraction.
- [USNO definitions](https://aa.usno.navy.mil/faq/RST_defs) and
  [official data API](https://aa.usno.navy.mil/data/api) for independent,
  minute-rounded city observations. They are coarse published checks, not
  precision keys or a claim that atmospheric uncertainty is below two seconds.

## Observer and apparent direction

Latitude is geodetic, positive north; longitude is east-positive and reduced
modulo 360. Elevation is meters above the adopted ellipsoid. At latitude phi,
N=a/sqrt(1-f(2-f)sin²phi). In the true equatorial frame at local GAST theta,
site = ((N+h)cos(phi)cos(theta), (N+h)cos(phi)sin(theta),
(N(1-f)²+h)sin(phi)). Its rotation velocity is omega cross site.
Transform both with the transpose of the bias-precession-nutation matrix
into ICRF, add Earth's barycentric reception position/velocity, and use this
observer in the existing converged light-time, solar-deflection and aberration
pipeline. This includes lunar parallax unconditionally and solar parallax;
no geocentric Moon shortcut is offered. Diurnal aberration is included.
No polar motion, vertical deflection, terrain map or gravitational bending by
Earth is inferred. The ellipsoid and rotation constants are explicit options.

Topocentric altitude is atan2(up, sqrt(east²+north²)) using the geographic
zenith. Angular semidiameter is asin(radius/topocentric_distance); upper-limb
mode adds it to the center's unrefracted altitude. Center mode adds zero.

## Atmosphere, elevation and horizon

Default options: upper limb, Bennett refraction, explicit pressure 1010 hPa,
temperature 10°C, horizon 0°, elevation 0 m, geometric dip disabled. All are
public options and are recorded in keys. Pressure 0 means vacuum, never an
implicit pressure estimate; temperature 0 means exactly 0°C. An explicitly
selected `standard_atmosphere` pressure model estimates pressure from elevation;
fixed pressure never changes automatically with height. The explicit elevation model replaces the pressure field with P=1013.25*(1-(0.0065/288.15)*h)^5.25588 hPa, for h<=11000 m; it uses geometric height as a geopotential-height approximation, extended down to -1000 m. This is the tropospheric model in [NASA report NAG2-175, pp. 4–6](https://ntrs.nasa.gov/api/citations/19950007312/downloads/19950007312.pdf). Temperature remains the separately supplied local value. Observer elevation
always changes the topocentric observer position, independently of dip.

The apparent horizon a_h is horizon_degrees minus optional dip. The geometric
spherical dip model is acos(R/(R+max(elevation,0))), R the explicit dip radius
(default WGS84 a). Negative elevations have zero dip, not an imaginary angle.
Bennett refraction (degrees) at apparent limb altitude a_h is
R_B(a) = (P/1010)*(283/(273+T)) / (60*tan((a+7.31/(a+4.4))*pi/180)).
The formula argument is clamped to [-1°,89°], negative refraction is clamped
to zero. This below-horizon continuation is a documented numerical convention,
not a physical accuracy claim; it prevents singular behavior at a=-4.4°.
No refraction means exactly zero. A constant refraction option may be used to
reproduce an explicitly specified published fixed horizon correction (default 34/60 degrees). This literal constant is not scaled by pressure or temperature.

The scalar crossing function is
F(t) = topocentric_center_altitude + semidiameter + R_B(a_h) - a_h.
Thus the selected limb crosses the refracted horizon. Refraction is evaluated
at the specified apparent horizon, not repeatedly at a center a semidiameter
below it; the placement of this convention is explicit. No limb darkening,
lunar mountains or atmospheric ray tracing is claimed.

## Window and grazing search

Search (start, start+window_days], start excluded and end included. The first
requested sign-changing crossing is returned. The public result is `event`
with an Instant, `always_above`, `always_below`, or `no_event` with reason
`opposite_event_only` or `tangency`. Tangency takes precedence as the reason
if both tangency and an opposite crossing occur. Only events inside the
stated window count. An exact touch without a sign change is not a rise/set.
Midnight sun, polar night and missing lunar events are ordinary results.

The search separates monotone spans at extrema rather than relying only on
fixed-step sign changes, so a short excursion can produce two detected events
inside one coarse sampling interval. Scan finite-difference slopes at at most
one-hour spacing, bracket each stationary point, refine it with the bracketed solver below, then
bracket crossings on the resulting altitude spans. Search controls, time
precision and near-tangency tolerance are explicit options. A body whose
clearance touches the tolerance band is never classified as always above or
below. The supported Sun/Moon daily altitude geometry and this numerical
search's convergence are validated against finer scans and grazing cases;
no generic guarantee for arbitrary oscillatory functions is claimed.

The numerical boundary band is the larger of grazing tolerance and local
altitude slope times time tolerance. A root within that time tolerance of the
start is excluded; restarting at a returned root therefore does not rediscover
it. The end is included within the same numerical resolution. A tangency is
recognized at a refined extremum within the grazing tolerance. This means
sub-tolerance excursions are deliberately classified as tangencies.

Public control defaults and supported bounds:

| Option | Default | Allowed |
| --- | ---: | --- |
| window_days | 1 | greater than 0, at most 366 |
| scan_step_seconds | 3600 | 60–3600 |
| derivative_step_seconds | 10 | 0.1–30 |
| time_tolerance_seconds | 1e-6 | 1e-8–0.01 |
| grazing_tolerance_degrees | 1e-9 | 0–1e-4 |
| pressure_hpa | 1010 | 0–2000 |
| temperature_c | 10 | −100–100 |
| horizon_degrees | 0 | −30–89 |
| elevation_m | 0 | −1000–100000; pressure model limited to 11000 |
| constant_refraction_degrees | 34/60 | 0–5 |
| earth_radius_m, dip_radius_m | 6378137 | ellipsoid 1e6–1e7, dip positive |
| earth_flattening | 1/298.257223563 | 0–less than 0.1 |
| rotation_radians_per_second | 7.292115e-5 | nonnegative |
| sun_radius_km, moon_radius_km | 695700, 1737.4 | positive, smaller than actual range |

Daily batches contain 0–366 consecutive windows of exactly 86400 UT1 seconds,
not civil-date windows in a time zone. Both events share the scan and extrema.
No global mutable cache, ephemeris interpolation or daily approximation is used.
The site velocity uses the specified Earth rotation rate; polar motion and
precession/nutation derivatives of the site vector are not included.

The default event calculation preserves the start Instant's ΔT as a constant
unless an explicit model is passed. Row models are always forwarded. Date-range
batches receive an explicit/default model and build each day's Instant from it.
They share location/options but never approximate ephemeris motion between days.

## Coverage and validation

The coverage policy/table is in SPEC.md. Validate the complete requested
window plus required internal sample epochs before returning a status; an
out-of-range window cannot masquerade as polar night. No analytic fallback.

Time residuals below |latitude|=60° have a 2 s tolerance. At and above 60°,
evaluate the same F at the expected event time and require |F|<=2 arcsec;
status still must agree. Reports split by body and by the 60° threshold.
Minute-rounded published observations retain their source precision separately
from precise external keys; their rounding interval is disclosed explicitly.

## M4 follow-up: reference convention and exact-model performance

The maintainer describes the reference as using an **extended Bennett-type**
formula and reports differences up to 7.6 s with refraction versus 0.13 s
without it. Nirayana implements the formula above at the apparent limb horizon,
with explicit pressure/temperature scaling and a clamped [-1°,89°] argument.
Its scalar correction is fixed for a given observer/horizon/options. No
additional extension, implicit atmosphere estimate or iterative reference
conversion has been adopted. The reference's extension coefficients, horizon
continuation and evaluation placement were not supplied or inspected, so the
observed spread does not establish which individual detail causes it.
These are different refraction conventions, not a new ephemeris error claim.

The follow-up replaces the refinement-only bisection with safeguarded weighted
secant steps. Every eighth step is a midpoint safeguard. A result terminates
only at an exact floating-point zero or a verified sign-changing bracket no
wider than the time tolerance; a small secant step alone cannot terminate.
The extrema scan, tangency criterion and window topology are unchanged.

A search prepares latitude/ellipsoid/horizon geometry once and memoizes exact
sample offsets in a call-local dictionary. Each new epoch computes one full
IAU 2006/2000A matrix and reuses it for GAST, the observer's ICRF transform and
apparent output. Previously those three uses recomputed it independently.
The Earth and Sun/Moon states, light time and aberration are still evaluated
at each distinct epoch; the daily moving geometry is not frozen or interpolated.
Rise/set already shared one daily scan and continue to do so. No global cache
or kernel-independent planetary approximation is introduced.


## Paired solar search (1.1.1 conditioning)

`riseSetSeries` / `rise_set_series` defaults to `searchStrategy: .automatic` /
`search_strategy="automatic"`. Only the paired solar batch predicts roots;
scalar `nextRise` / `nextSet` retain the exact 1.0 search and published outputs.
Use `.scan` / `"scan"` to retain the original batch algorithm as well.

Eligibility is decided per day, with a one-day window, built-in default or constant
ΔT, and the standard ellipsoid, rotation rate and solar radius. Atmospheric,
disc and horizon choices still enter the full defining altitude function.
The effective centre threshold must be within ±2° and the declination within
±25°. Every prediction/refinement sample requires finite |cos(H₀)| < 0.9 using
cos(H₀) = (sin(h₀) − sin(φ) sin(δ)) / (cos(φ) cos(δ)). Later guesses extrapolate
up to six preceding event offsets. These guesses are never returned directly.

Every refinement recomputes the full apparent position, Earth state, GAST
and bias-precession-nutation matrix. The rotation slope dh/dt is
−cos(φ) cos(δ) sin(H) / cos(h) × 360/86400 degrees/second. A secant through
two full evaluations may replace this slope when its sign agrees and its
magnitude differs by less than 10%. An accepted root is an evaluated point
whose residual/slope is at most one eighth of the requested time tolerance.
Eight iterations are allowed; steps over 1800 s fall back to the scan.

Both rise and set must converge with the expected slope sign and magnitude
above 0.0005 degrees/second, lie at least 600 s from a window edge, and be
more than 3600 s apart. Any failed condition restores the established scan.
Ill-conditioned/grazing geometry, the Moon and custom clocks/geometric constants
use the scan. Prior-day seeds never bypass the current day's guards. The 0.9
bound keeps crossings at least 25.84° from a meridian; the rate guard additionally
protects against small daily altitude amplitude at high latitude. The original four statuses and both `no_event` reasons remain.

The historical M7 annual comparison at five latitudes found at most 0.4963 microseconds of
batch-root movement versus the scan, below the existing one-microsecond
bound; both higher-latitude batches were exact. Published scalar keys and
canon measurements did not move. See [M7-REPORT.md](M7-REPORT.md) for timing,
validation scope and reproducible commands. This is a different root-search
strategy, not an interpolated or reduced apparent-position model.

The 1.1.1 before/after and latitude-dependent scan counts are in
[LATITUDE-REPORT.md](LATITUDE-REPORT.md). All physical models and search
tolerances are unchanged; only well-conditioned days gain prediction.
