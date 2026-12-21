# Sidereal time, chart angles and whole-sign cusps

This specification was recorded before the M3 implementation. M4 rise/set,
refraction and other house systems are outside its scope.

## Sources and time scales

- IERS Conventions (2010), [chapter 5](https://iers-conventions.obspm.fr/content/chapter5/icc5.pdf),
  sections 5.5.7–5.5.8 and equation 5.32: ERA, equation of the origins and GMST.
- Pinned ERFA 2.0.1 documentation and unchanged `gmst06`, `gst06`, `gst06a`,
  `pnm06a`, `nut06a`, `obl06`, `hd2ae` routines. The latter documents the
  hour-angle/declination-to-horizon geometry and east-positive azimuth.
- [JPL Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html),
  quantities 7 (local apparent sidereal time), 30 (TDB−UT), 49 (DUT1), and
  reference-frame definitions. Horizons' native of-date frames use IAU76/80
  with observed Earth-orientation corrections, rather than IAU 2006/2000A.

`Instant.ut` is UT1, never UTC. `Instant.tt` is UT1 plus the selected ΔT;
per-row ConstantDeltaT is authoritative. Pass both as the existing two-part
Julian dates, midnight plus fraction, without collapsing to scalar JD.
IAU 2006 GMST = ERA(UT1) plus the precession polynomial in TT (IERS 5.32),
via ERFA `gmst06`. IAU 2006/2000A GAST = wrap(ERA(UT1) − EO(TT)), via
`gst06` with the IAU 2006/2000A bias-precession-nutation matrix. This is
algebraically ERFA `gst06a`, with the matrix also yielding true obliquity.
GAST includes the full equation of the equinoxes, not only dpsi*cos(epsilon).

Local sidereal hours = wrap24(Greenwich radians * (12/pi) + longitude/15).
Longitude is finite and east-positive; reduce it modulo 360 before arithmetic.
Thus 400° and 40° are deliberately equivalent, as are −320° and 40°.
`kind` is `mean` (GMST) or `apparent` (GAST, default). No empirical DUT1,
leap-second or polar-motion correction is inferred from UT1 inputs.

## Geometry and quadrant selection

Let phi be geographic latitude, theta local GAST in radians, and epsilon true
obliquity: IAU 2006 mean obliquity plus IAU 2000A nutation in obliquity at TT.
The local zenith is u = (cos(phi)cos(theta), cos(phi)sin(theta), sin(phi)),
the east vector is e = (-sin(theta), cos(theta), 0), and the ecliptic normal
in the true equatorial frame is n = (0, -sin(epsilon), cos(epsilon)).
Latitude specifies this zenith's angle above the equatorial plane: ordinary geodetic
latitude is used as given, with no polar motion or deflection of the vertical.
This is geometric chart orientation, without refraction, parallax or elevation.

The horizon/ecliptic intersection is n cross u. Its ecliptic components are

```
x = -(cos(epsilon)*cos(phi)*sin(theta) + sin(epsilon)*sin(phi))
y = cos(phi)*cos(theta)
length = sqrt(x*x + y*y)
east = -x*sin(theta) + y*cos(epsilon)*cos(theta)
```

Select (x,y) when east > 0 and (-x,-y) when east < 0. The Ascendant is
wrap360(atan2(y,x)*180/pi) for this selected direction. This picks the point
on the eastern horizon with positive instantaneous altitude rate as Earth
rotates, in both hemispheres. It avoids division by tan(phi), a one-argument
arctangent and any hemisphere-dependent 180-degree guess.

The MC is wrap360(atan2(sin(theta), cos(epsilon)*cos(theta))*180/pi).
Its true-equatorial right ascension is theta: hour angle zero, hence upper
culmination, rather than the IC at hour angle pi. At high latitude, upper
culmination need not be above the horizon; the branch does not change with
altitude or with the hemisphere. ARMC is wrap360(local GAST * 15).

Nutation enters all angles through GAST (nutation in the equation of the
origins) and the Ascendant/MC projection through true obliquity. It is not
added again to the resulting ecliptic longitudes. For sidereal output, the default `mean_equinox` convention first removes
longitude nutation dpsi from Ascendant/MC, then subtracts the ayanamsa.
`apparent` preserves the previous direct subtraction from the true-equinox
angles. GAST, true obliquity and the horizon/meridian branches stay the same
in both modes. ARMC is an equatorial rotation angle and stays unchanged. All existing explicit and `reference_j2000`
compatibility ayanamsas, including optional ayanamsa nutation, are accepted.

## Polar and numerical behavior

Latitude must be finite in [-90,90]. Exactly ±90 throws typed `AngleError`
(`polarLocation` in Swift, `PolarLocationError` in Python), before computing
an arbitrary meridian or Ascendant. Non-finite/out-of-range arguments fail.

Ordinary latitudes through ±89, and finite values closer to a pole, are
supported. There is no blanket rejection above a polar circle. At isolated
sidereal angles the intersection is tangent to the daily horizon motion;
neither antipodal point is strictly rising. At a polar-circle coincidence,
the horizon and ecliptic planes can coincide instead. Both cases throw typed
`undefinedAscendant` / `UndefinedAscendantError`, never a fabricated angle.

For a reproducible binary64 singularity guard set tolerance = 64*2^-52.
Reject length <= tolerance (indeterminate plane intersection) or
abs(east) <= tolerance*length (no reliably eastward branch). This guard is a
numerical convention, not a claimed angular accuracy near degeneracy. Near a
tangency the chosen rising branch can change by 180 degrees: this is a real
loss of a uniquely rising point, not a continuity error to smooth away.

## Whole-sign cusps and batches

For final (tropical or sidereal) Ascendant A, first = 30*floor(A/30).
The twelve cusps are wrap360(first + 30*k), k=0..11, in that order. They are
exact integer-degree sign boundaries. MC does not set cusp 10; even when MC
and Ascendant share a sign or adjacent signs at extreme latitude, the cusps
remain this sequence. Return them with every `Angles` value (immutable tuple
in Python, immutable stored array in the Swift Sendable struct).

`Instant.sidereal_time(kind, longitude)` / `Instant.siderealTime(kind:longitude:)`
and `Instant.angles(latitude, longitude, zodiac)` / `Instant.angles(latitude:longitude:zodiac:)`
need no ephemeris file. `Ephemeris` forwards the same operations. Public
Python module functions are also available. For many instants at one location,
`angle_series` / `angleSeries` validates the location and zodiac once and
reuses its latitude trigonometry; each instant gets its own full orientation.
Results preserve order; empty input returns empty output; errors abort the
call without partial results. No global mutable cache or abbreviated model.

## Validation and reported bands

Compare Ascendant, MC and ARMC by shortest separation in degrees converted
to arcseconds; default tolerance 0.5 arcsec. Compare sidereal hours modulo 24
and convert the error to time seconds; default tolerance 0.01 s. Whole-sign
cusps must be exactly the supplied sign boundaries (12 finite multiples of
30 in [0,360)), with no tolerance at a different sign.

Angle reports split `nonpolar` (abs(latitude) < 66 degrees) from `polar`
(abs(latitude) >= 66 degrees). The fixed reporting split includes both
instantaneous polar circles and their nearby ill-conditioned cases; the actual
geometry always uses date-dependent true obliquity. Expected-error vectors may
use only `expect.error` = `polar_location`, `undefined_ascendant` or
`invalid_input`; an absent or different error fails. Imported external M3 keys are recorded in [M3-FOLLOWUP.md](M3-FOLLOWUP.md).
JPL-supported checks and geometric invariant tests are reported separately; geometry tests are not external numerical keys.
