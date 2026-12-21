# M4 follow-up: external validation and launch-time event cost

Both supplied files were copied byte-for-byte from the authorized numeric
vectors directory and verified against the maintainer's SHA-256 values.
The reference's source and the rest of its repository were not read.

## External comparison and refraction

The event file contains 348 status checks: 270 events, 40 always-above,
36 always-below, and two `no_event(opposite_event_only)` rows. Of the events,
172 use the below-60° time test and 98 use the high-latitude altitude test.
All 348 statuses and both supplied reason fields pass. The separate tangency
retests reported by the maintainer are not in this file; the project's tangent
and close-pair tests continue to pass in both languages.

The corrected Vostok rows include a real Moonrise about 1.86 days into a two-day
window. The maintainer reports that the reference's own shorter search span
had hidden it behind a “circumpolar” return code, producing two incorrect keys.
Nirayana's window/status semantics are unchanged. This joins the recorded
reference-side ΔT tidal-rescaling and future sidereal-time findings. The
maintainer's 15.2-second station-date agreement is also recorded; neither
supplied M4 file contains station-search keys, so it is not independently
remeasured here.

| Refraction convention | Timed rows, abs(latitude)<60° | Maximum time error | High-latitude rows | Maximum altitude residual |
| --- | ---: | ---: | ---: | ---: |
| Bennett versus reference extension | 86 | 7.613603 s | 47 | 56.568591 arcsec |
| None | 86 | 0.131002 s | 51 | 0.742668 arcsec |

The reported refracted rise/set pattern is earlier rises and later sets, rather
than a common time offset. These time bounds apply only below 60°; high-latitude
events are compared in altitude, not silently assigned the same time bound.

Nirayana retains Bennett's apparent-altitude formula:

`R = (P/1010) * (283/(273+T)) / (60*tan((a+7.31/(a+4.4))*pi/180))` degrees.

Here `a` is the apparent limb horizon after optional geometric dip, clamped
to [-1°,89°]. Refraction is floored at zero. Fixed pressure 0 is vacuum,
temperature 0 is 0°C, and an elevation-pressure estimate is explicit. The
reference is described by the maintainer as an extended Bennett-type model.
Its extension coefficients, continuation and evaluation placement were not
provided or inspected. We therefore document the formulas we actually use
and the measured spread without guessing which undisclosed extension causes it.

The keys contain no tolerance overrides. Consequently their raw 2 s / 2 arcsec
report has **133 refraction-convention failures**, all numeric; no status,
reason, unrefracted or ayanamsa-position comparison fails. Both event tolerance
fields are now accepted, validated as finite/nonnegative, and selected by
latitude. Unknown convention fields still fail, and status/reason remain exact.

[Raw report](M4-REFERENCE-RAW.md) preserves those results.
The separate [comparison report](M4-REFERENCE-COMPARISON.md) uses an explicit
**10 s / 60 arcsec** refraction-only profile and has zero failures. This is a
local convention-comparison profile, not a new scientific accuracy claim or
a default tolerance change. It is applied in memory by `tools/m4_reference.py`;
no supplied expected number, physical option or file byte changes. Future
external rows may specify their chosen bounds directly.

The four additional ayanamsas each have 24 position rows: Krishnamurti,
Raman, Fagan–Bradley and Yukteshwar. All 96 pass. Maximum longitude error is
0.019956 arcsec; latitude 0.000489 arcsec. Their existing anchors remain
**fitted to a reference implementation at J2000, not published**.

## Kernel-independent orientation

Angles and sidereal time now work outside both the opened kernel's range and
the full DE440 span in standalone, Instant and Ephemeris APIs. They calculate
Earth orientation/horizon geometry without a planetary state. This corrects
the unnecessary M4 angle guard and is explicitly documented; it is not a
planetary fallback. Mathematical/model limits and polar/invalid-input errors
still apply. Positions, analytic nodes, Cartesian states and Sun/Moon events
continue to raise typed coverage errors with supported dates. Tests cover
1200, 1980, 2050 and 2800 with the 1990–2030 CI kernel.

## Performance diagnosis and change

A 2025-03-21 Sun rise/set search at latitude 45°, longitude 0° previously made
270 full altitude evaluations and computed the same orientation three times
at each sample. Rise and set already shared their daily scan; the redundant
work was inside that shared search.

The search now prepares observer/ellipsoid/horizon constants once, memoizes
exact sample offsets locally, and reuses one exact orientation matrix for
GAST, the site transform and apparent output. Safeguarded weighted secant
refinement reduces that example to **87 unique full altitude evaluations**.
Every eighth refinement is a midpoint safeguard; termination requires an
exact floating-point zero or a verified bracket within the requested time
tolerance. The hourly extrema scan and four-status topology are preserved.

The Sun's and Earth's time-dependent states are still evaluated at each new
epoch. We do not freeze a day's solar direction or interpolate planetary motion.
There is no mutable global cache, atmospheric-model change or numerical fallback.
The comparison with the former bisection path agrees within 2 microseconds on
the explicit regression case; independent JPL keys and grazing tests also pass.

Paired single-thread release benchmarks used the same DE440s kernel and options,
365 UT1 days starting 2025-01-01 at latitude 45°, longitude 0°, on macOS arm64
with Swift 6.3.3. Baseline `5b623c58433c2b2372321e9185f0c148f693549c` was rebuilt
from this repository's archived source. Three runs per version/body; table
shows the median, with kernel opening outside timing and both daily events inside.

| Body | Before, seconds/year | After, seconds/year | After, days/s | Speedup |
| --- | ---: | ---: | ---: | ---: |
| sun | 4.319481 | 0.773803 | 471.696 | 5.58× |
| moon | 4.413618 | 0.896760 | 407.021 | 4.92× |

The Sun batch drops from the original reported 4.46 s to about 0.77 s (paired
baseline median 4.32 s). That is a substantial improvement, but it is not a
claim that a synchronous 0.77-second launch operation is imperceptible.
No broader M2 series optimization or M5 work is included.

## Validation and reproduction

- 247 full-data Python tests and 44 Swift tests pass locally.
- 192 independent JPL event keys retain their 2 s / 2 arcsec bounds and pass.
- M2 and M3 language-parity regressions retain their prior results.
- Event parity now includes the supplied M4 event rows, and the 96 additional
  ayanamsa-position rows are also compared directly between Swift and Python.
  See [the full-range parity report](M4-FOLLOWUP-PARITY.md).
- CI uses the committed kernel and only the subset of supplied dates it covers;
  local full-range checks use the already pinned DE440/DE440s kernels.
- Supplied hashes remain unchanged; source-policy/header/size checks pass.

```sh
python tools/m4_reference.py --kernel "$DE440_PATH" --report /tmp/m4-raw.md
# Raw run intentionally reports the documented refraction-convention failures.
python tools/m4_reference.py --kernel "$DE440_PATH" --refraction-seconds 10 --refraction-arcsec 60 --report /tmp/m4-comparison.md
python bench/m4.py --probe "$NIRAYANA_PROBE" --kernel "$DE440_PATH" --benchmark --report /tmp/m4-parity.md
```

The milestone pull request carries the final CI run links. M5 remains unstarted.
