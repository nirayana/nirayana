# M2 positions and sidereal conventions

Recorded before implementation. This specification is part of SPEC.md.
No M3 angles, sidereal time, events or eclipses are introduced.

## Primary sources

- Park et al. (2021), [DE440/DE441](https://doi.org/10.3847/1538-3881/abd414),
  and [NAIF SPK specification](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/spk.html):
  barycentric states, body identifiers and light-time geometry.
- ERFA 2.0.1, pinned commit `9915ba38c9365f8b0738269b8c2ac1fdd5f8dee3`,
  `ld`, `ab`, `pfw06`, `fw2m`, `nut06a`, `obl06`, `p06e`, `faom03` and
  their dependencies. Unchanged BSD-3 files are listed with hashes in
  PROVENANCE-ERFA-M2.md. Their documentation cites the equations below.
- Urban & Seidelmann (eds.), *Explanatory Supplement to the Astronomical
  Almanac*, third edition (2013), equations 7.40 (aberration) and 7.63
  (finite-distance deflection); Klioner (2003), AJ 125:1580,
  [doi:10.1086/367593](https://doi.org/10.1086/367593).
- Capitaine, Wallace & Chapront (2003), A&A 412:567, P03 precession;
  IAU 2006 adoption, implemented by ERFA. `p06e` corrects the sign of the
  fifth-order general-precession coefficient misprinted in Hilton et al.
- Simon et al. (1994), A&A 282:663–683, and IERS Conventions (2003),
  [Technical Note 32](https://iers-conventions.obspm.fr/content/tn32.pdf):
  mean lunar ascending node, as documented by `faom03`.
- [JPL Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html) and
  [API](https://ssd-api.jpl.nasa.gov/doc/horizons.html): independent queries.

## States, light time and relativity

Use the exact IAU au, 149597870.7 km, and exact speed of light, 299792.458 km/s.
Reception is the input Instant's TDB. The observer is Earth center (399) for
geocentric output and Sun center (10) for heliocentric output. States and all
light-time iterations use DE440 barycentric J2000/ICRF-aligned vectors.

For target X and observer O, iterate
`tau[n+1] = norm(X(t - tau[n]) - O(t)) / c`, starting at zero. Stop when the
change is <= 1e-7 seconds, with at most 12 iterations. Both values are explicit
API options; failure to converge is an error. Re-evaluate the target at the
accepted emission time. With light time disabled use the reception epoch.
No Shapiro delay is included; it is a declared limit of this M2 pipeline.
Distance is the Euclidean retarded (or geometric) range, unchanged by angular
relativistic corrections. Coverage must include every emission and speed-sample
epoch; no extrapolation or fallback occurs at kernel edges.

Normalize the direction `p = (X - O)/range`. Solar deflection uses ERFA `ld`
with solar mass 1, `q = unit(X - S)`, `e = unit(O - S)`, and `em = |O-S|/au`.
The Sun is evaluated at reception for this single-deflector approximation.
The explicit limiter defaults to `1e-6 / em²`, the ERFA solar-limiter
convention. The finite source direction q is retained, including for the Moon.
Deflection is skipped for the Sun itself and for a heliocentric observer, where
self-deflection has no meaning in this formula. These are defined inapplicable
cases, not alternative models selected on numerical failure.

Annual aberration uses ERFA `ab`: barycentric observer velocity divided by c,
`sqrt(1-dot(v,v))`, and observer-Sun distance in au. For the heliocentric
observer the solar potential term is disabled with infinite distance; the
special-relativistic velocity term remains. Its value at the solar center is
not modelled. Normalize after deflection before aberration/rotation.

## Frame rotations and the meaning of true ecliptic

Use TT for ERFA frame quantities. IAU 2006 Fukushima–Williams angles include
frame bias. Mean equator/equinox of date uses `fw2m(gamma, phi, psi, epsilon)`;
true equator/equinox uses `fw2m(gamma, phi, psi+dpsi, epsilon+deps)`, where
`nut06a` supplies IAU 2000A nutation adjusted for IAU 2006 precession.

Equatorial output is right ascension/declination in degrees. Ecliptic output
rotates the equatorial vector about x by +epsilon in the coordinate convention
`(x, cos(e)*y + sin(e)*z, -sin(e)*y + cos(e)*z)`. For true output use true
obliquity `obl06(TT)+deps` and the true equinox; nutation enters both the
bias-precession-nutation matrix and obliquity. This retains the mean ecliptic
plane of date with longitude referred to the nutated equinox (the conventional
"true ecliptic of date"); it is not an independently oscillating orbital plane.
Mean output uses mean obliquity and the mean equinox, omitting nutation.

`precession_nutation=false` disables the entire bias-precession-nutation step:
equatorial axes remain ICRF; ecliptic axes are ICRF rotated by the IAU 2006
J2000 mean obliquity. In this case `equinox` has no effect. This definition makes
the switch an actual pipeline bypass rather than a hidden partial rotation.

Convert with `longitude=atan2(y,x)` normalized to [0,360),
`latitude=atan2(z,hypot(x,y))`; use degrees throughout the public API.
The tropical Sun at heliocentric origin is defined as six zeros. Sidereal
output applies the same zodiac subtraction and its rate to that longitude. Other zero-length or
singular node directions produce a typed error.

## Daily speeds

SPK states provide analytic Cartesian velocities. Full apparent spherical
rates include light time, corrections, frame motion and sidereal precession,
so differentiate the complete final pipeline centrally at ±60 seconds by
default (explicit `speed_step_seconds` option, 0.001–3600 s). Longitude uses the shortest
angular separation across zero; distance and latitude use ordinary differences.
Divide by `2*step/86400` for rates per day. Recompute ERFA TDB-TT for both samples,
holding the input Instant's delta T constant; these are rates with the chosen
UT1/TT offset fixed, not derivatives of a fitted historical delta T curve.
Halved/doubled steps and station sign changes are structural validation checks.

## Nodes

Nodes are geometric orbital directions, not light-emitting bodies: light time,
deflection and aberration switches do not affect them. Their origin must be
geocentric. Distances and radial speeds are defined as zero, with no claim
that these directions identify a material object's range.

Mean node: ERFA `faom03(T)` with TT centuries from J2000 (the documented
negligible substitution for TDB), in the mean ecliptic/equinox of date.
This is the IERS Conventions (2003) / Simon et al. (1994) edition documented
in pinned ERFA `faom03.c`, rather than the classical Meeus/ELP edition.
Default true-equinox output includes nutation in longitude through the final
rotation; mean-equinox output omits it. Structural tests confirm both the
mean argument and the added ERFA nutation at epochs from 1850 to 2145.
We retain this published fundamental argument instead of fitting it to the
reference; the maintainer approved 0.5 arcsec for the reported 0.31 arcsec
maximum residual. Its arcsecond polynomial is
`450160.398036 + T*(-6962890.5431 + T*(7.4722 + T*(0.007702 - 0.00005939*T)))`.

True node: take simultaneous geometric Moon minus Earth r and v, i.e. segment
301 minus 399 with their shared Earth–Moon barycenter. Rotate both by the same
instantaneous mean-ecliptic-of-date matrix, without adding the time derivative
of that matrix to v. Compute `h = r cross v`, and the ascending direction
`n = (-h_y, h_x, 0) / hypot(h_x,h_y)`. This is the osculating plane of the
instantaneous lunar orbit relative to the moving mean ecliptic plane; no
smoothing or mean-orbit substitution is applied. Rotate n back into ICRF before
applying the requested output frame. True-equinox output adds the selected
nutation through that output rotation. Speeds differentiate this same geometry.

## Ayanamsas and unresolved historical anchors

For an explicit anchor (TT epoch E, mean ayanamsa A_E in degrees), define
`A(t) = A_E + (p_A(t)-p_A(E))*180/pi + nutation_term`, where p_A is the IAU
2006 general precession in longitude from ERFA `p06e`. The optional nutation
term is `dpsi(t)*180/pi`, not the difference of nutation at the two epochs:
the anchor is explicitly a mean-equinox value. `include_nutation=false` is the
default for every non-tropical name so that mean and true conventions remain
separate and visible. Tropical always returns exactly zero.

Supported names are `lahiri`, `krishnamurti`, `raman`, `fagan_bradley`,
`yukteshwar`, and `tropical`. Default `explicit` mode requires both `epoch_jd`
(TT, scalar or split) and `epoch_degrees` for the five non-tropical names.
Alternatively, select `reference_j2000` to use the exact maintainer-supplied
compatibility anchors in [AYANAMSA-ANCHORS.md](AYANAMSA-ANCHORS.md), with
provenance **fitted to a reference implementation at J2000, not published**.
The mode cannot be combined with explicit epoch/value arguments. It carries
the reference's definitional choices, including precession handling; it is
not an independent historical derivation. A future directly sourced published
definition takes priority as the primary path, leaving this compatibility mode
available only by explicit selection. In particular, the Lahiri fit is not a
verification of the Calendar Reform Committee definition.

| Name | Definition source / current evidence | Anchor default |
| --- | --- | --- |
| lahiri | Government of India, Calendar Reform Committee report (CSIR, 1955), the requested 1956 definition. [Bibliographic record](https://openlibrary.org/books/OL19169079M/Report_of_the_Calendar_Reform_Committee_Government_of_India.) verified; original numerical definition not accessible. A Spica-fixed substitute is not used. | Required parameter |
| krishnamurti | K. S. Krishnamurti's original definition: primary numerical text not verified; secondary tables and software values excluded as evidence. | Required parameter |
| raman | B. V. Raman's original definition: primary numerical text not verified. | Required parameter |
| fagan_bradley | Fagan/Bradley original sidereal definition: primary numerical text not verified. | Required parameter |
| yukteshwar | Sri Yukteshwar's original definition: primary numerical text not verified. | Required parameter |
| tropical | Definition: no zodiac offset. | Exactly zero |

Since the M3 follow-up, sidereal output defaults to
`longitude = wrap(mean_equinox_longitude - A(t))`. The explicit `apparent`
convention retains the previous requested-frame longitude minus A(t).
The output matrix is mean-of-date by default for sidereal positions. Subtracting
the zodiac offset leaves that frame's latitude and distance unchanged; selecting
the mean equatorial frame can change declination relative to a true frame.
This also applies to the longitude field of equatorial
output (an explicitly shifted right-ascension coordinate, not a new pole).
A sidereal zodiac object carries the same explicit anchor/nutation options.

## Open conventions and defaults

- Planet reference defaults to `barycenter` for Mercury–Pluto for a consistent
  choice covered by DE440. `center` selects 199, 299, 499, ... 999 and fails
  explicitly when the kernel lacks that target. DE440 supplies planetary
  center offsets only for Mercury/Venus; no center-to-barycenter fallback.
  Sun and Moon always use their centers, independent of this option.
- Origin defaults geocentric; frame ecliptic; equinox true-of-date. All four
  correction switches default true and are exposed in both language APIs.
- Light-time convergence, solar limiter, treatment of Sun/Moon/heliocentric
  deflection, node geometry, speed step and every ayanamsa's nutation setting
  are explicit above. Published historical anchors remain unresolved; the fitted compatibility
  mode is separately labeled and opt-in.
- Published delta T remains unchanged and unadjusted for ephemeris tidal
  acceleration. Vector rows construct ConstantDeltaT when requested.
- Truth, JPL-grade reference and analytic parity sets are reported separately.
  Parity is descriptive, never a pass/fail accuracy target. Counts of boundary
  changes use partitions of 30°, 360/27°, 360/108°, and 0.5° for sign,
  nakshatra, pada and D60 respectively, at the supplied longitude convention.

## Batch evaluation

The scalar and two batch entry points share the same numerical pipeline.
See the [batch contract](SPEC.md#batch-evaluation-contract) for ordering,
errors, empty inputs and immutable context lifetime. Many-body batches reuse
three reception/speed-sample matrices and observer states across all bodies.
A series across unique instants evaluates fresh contexts at each time.

The heliocentric convention is explicitly `X(t-tau)-S(t)`, with Sun-center
NAIF 10 at reception TDB, target at emission TDB, output axes at reception TT,
and aberration from the Sun's barycentric velocity at reception. No solar
self-deflection or solar-center potential term is applied. The maintainer's
reported 0.64 arcsec heliocentric residual is recorded as an unresolved
reference-convention difference; the reference's precise convention has not
been inferred from its source. The independent JPL checks remain unchanged.


### Sidereal convention selection (M3 follow-up)

The zodiac's `convention` is `mean_equinox` (default) or `apparent`.
Swift uses `.sidereal(definition, convention: .meanEquinox)` / `.apparent`;
Python uses `Sidereal(definition, convention='mean_equinox')` / `'apparent'`.
The default uses a mean-of-date frame even if PositionOptions requests a true
of-date equinox. Explicit mean-of-date and disabled frame rotation remain
effective. The apparent option preserves PositionOptions exactly, including
mean-of-date when explicitly requested; it does not force a true frame.
The rule also applies to equatorial coordinates via the mean equatorial
matrix. The position offset and all rate samples use the same convention.
The heliocentric Sun's defined zero direction keeps its existing zodiac-offset
behavior. Ayanamsa `include_nutation` remains an independent explicit offset
choice; standalone ayanamsa values and fitted anchors are unchanged.
