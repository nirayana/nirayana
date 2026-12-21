# M2: apparent positions, rates, nodes and ayanamsas

M2 adds Swift/Python apparent positions and speeds for Sun, Moon and
Mercury–Pluto; mean and osculating lunar nodes; and explicit epoch-anchor
ayanamsas. The four correction steps are public switches in both languages.
Geocentric/heliocentric origins, ecliptic/equatorial frames, true/mean equinoxes,
planet center/barycenter selection and per-row constant delta T are supported.

**Review gaps:** the 100,000 apparent positions/s target is not met; 14 known
heliocentric angular checks remain outside reference bounds. Published
historical ayanamsa definitions remain unverified, while exact J2000
compatibility anchors and all 2,954 supplied external keys are now adopted. No M3 work is included. This branch starts from the
accepted M1 head. PR #1 is still unmerged at preparation time, so the PR into
main also contains that dependency until the maintainer merges it.

## Independent accuracy checks

19 recorded JPL Horizons queries cover all ten material bodies, seven epochs
in 1800–2200, geocentric and heliocentric origins, apparent inertial coordinates,
mean/true equatorial coordinates and mean/true ecliptic coordinates. Sun-at-Sun
is excluded as a zero-range convention. There are **665 rows / 3,990 compared
position/rate components**, run through both Swift and Python.

| Sample group | Rows | Longitude max / P99 (arcsec) | Latitude max / P99 (arcsec) | Longitude speed max / P99 (deg/day) | Failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixture: 1995, 2000, 2025 | 285 | 0.00117756 / 0.00113207 | 0.000467445 / 0.000465806 | 5.86168e-7 / 5.78967e-7 | 0 |
| Full DE440: 1800, 1900, 2100, 2200 | 380 | 0.0227670 / 0.0203474 | 0.0105537 / 0.00232468 | 6.59733e-7 / 6.06008e-7 | 0 |

Angle tolerances are 0.05 arcsec within 1900–2100 and 0.5 outside; longitude
speed tolerance is 1e-5 deg/day. Ancillary checks use explicit 1e-7 au distance,
1e-5 deg/day latitude-speed and 1e-7 au/day radial-speed bounds, recorded in
each JPL-derived row; these do not replace a later validation-team convention.
Detailed tables: [fixture](VALIDATION-POSITIONS.md),
[full range](VALIDATION-POSITIONS-FULL.md).

Horizons currently returns **DE441**, while Nirayana evaluates **DE440**.
Its native date-frame output uses IAU76/80. To isolate that frame difference,
keys start from Horizons' apparent ICRF directions and independently rotate
those directions with pinned ERFA `ecm06` + nutation, or `pnm06a`/`pmat06`,
into the requested IAU 2006 frames. Original responses, URLs, hashes, numeric
lines and exact requested epochs are retained. A centered difference of the
two adjacent Horizons directions supplies speed keys. No Nirayana state is
used to produce an expected value. The constant TT−UT1 value is derived from
the response's time offsets, including DUT1 after 1962.

All four maintainer-supplied external files were copied byte-for-byte and their
complete SHA-256 digests verified, reading only the authorized vectors directory.
[Anchor provenance and hash inventory](AYANAMSA-ANCHORS.md). Both Swift and
Python reproduce all **230 ayanamsa keys with zero failures**, maximum
**0.0010049504908238305 arcsec** (the team's 0.001 arcsec rounded report).
Each name has exactly one distinct epoch/value pair across the file. Both
languages adopt the supplied full-precision decimal literals directly; the
human-readable sexagesimal values are not used.

The new `reference_j2000` mode is **fitted to a reference implementation at
J2000, not published**. It is an opt-in compatibility fit carrying the
reference's definitional and precession choices, not an independent historical
derivation. A later sourced published definition is the primary path; these
fits remain compatibility mode. Bare names continue requiring explicit anchors.

The Python full-DE440 rerun passes all geocentric position reference rows and
all distance checks. It retains **14 angular failures**, all heliocentric
pipeline probes: 13 longitude and one latitude. Maximum longitude difference
is 0.6416718334 arcsec; maximum latitude difference is 0.0585742178 arcsec.
No extra tolerance is applied to suppress these known convention differences.
[Reference report](VALIDATION-M2-REFERENCE.md),
[ayanamsa report](VALIDATION-AYANAMSA-REFERENCE.md).

Mean node retains the published IERS 2003/Simon et al. 1994 polynomial via ERFA,
with nutation present in default true-equinox output. The reported 0.31 arcsec
residual is within the maintainer-authorized 0.5 arcsec bound for this model.
Heliocentric Mercury/Venus/Mars residuals up to 0.64 arcsec remain an explicit
reference-convention difference; the Sun reception/emission and aberration
choices are documented in SPEC.md. Nodes keep zero range and radial rate.
The team's speed residuals are independent of steps from 10 to 3600 s, and
are excluded from acceptance by request. `--reference-rates-informational`
reports those residuals separately for `reference_jpl` rows; JPL truth rates
remain strict. Explicit per-row tolerances continue to take precedence.

| Validation set | Status | Acceptance behavior |
| --- | --- | --- |
| Truth | Own 665 JPL-derived rows pass; team's set pending | Requested bounds are pass/fail |
| Reference, JPL-grade | 230 ayanamsa rows pass; 1,152 position rows pass; 420 pipeline rows retain 14 angular failures | Reference rates informational by explicit instruction; other bounds enforced |
| Analytic parity | 1,152 rows evaluated; zero sign/nakshatra/pada/D60 boundary changes | Descriptive P50/P90/P99/max only; see VALIDATION-M2-ANALYTIC.md |

Set identity cannot change the calculation. Parity reports count sign,
nakshatra, pada and D60 partition changes in ecliptic longitude; they never tune
models or enforce agreement with the analytic approximation. Malformed inputs
and unknown functions fail in all sets.

## Language agreement, controls and scale

**175 Python tests and 31 Swift tests pass locally**, including the existing
full-range testpo checks and all 665 new apparent rows in both languages.
Structural checks cover each switch, missing planetary centers, node geometry,
thread sharing, station sign changes, speed-step convergence, explicit anchors,
nutation and sidereal subtraction. Batch checks cover exact scalar equivalence,
order/duplicates, concurrent use, empty/error cases and counted frame/state reuse. No structural fixture is presented as an
independent astronomical key.

An optimized Swift probe and Python compare 1,152 cases covering all twelve
bodies/directions, each correction bypass, both frames, both equinoxes,
heliocentric output, sidereal output and ayanamsa nutation. **All 8,064 fields
match exactly** in the local run, satisfying the 1e-12 relative threshold.
The synthetic 23° J2000 anchor tests parameter propagation only. An additional
460 cross-language comparisons cover the adopted fits at all 230 supplied
epochs, both with and without nutation; **all 460 match exactly**. CI runs
both comparisons on macOS.

The actual Python command-line runner handles **50,000 JSONL rows / 300,000
measurements in 13.743 s**, including parsing and report writing. The scale test
repeats independent recorded rows; it does not claim 50,000 distinct scientific
samples. [Reproducible language/performance report](VALIDATION-M2-PARITY.md).

## Performance and remaining optimization work

Hardware: **Apple M4 Max (Mac16,5)**. Apple Swift 6.3.3, optimized release build,
single-threaded, 10,000 positions per mode. Timings include Instant creation,
all default corrections, both ±60-second samples and all six result fields.

| Workload | Apparent positions/s | Seconds for 10,000 |
| --- | ---: | ---: |
| Full default, Moon scalar | 13,667 | 0.731713 |
| Full default, ten-body mix scalar | 14,434 | 0.692824 |
| Ten bodies per instant, scalar calls | 15,143 | 0.660359 |
| Ten bodies per instant, batch | 43,130 | 0.231857 |
| Moon at unique instants, scalar series | 13,722 | 0.728748 |
| Moon at unique instants, batch series | 13,573 | 0.736748 |
| Moon with frame bypass | 26,140 | 0.382561 |
| Moon geometric | 56,689 | 0.176401 |
| Instant creation only | 487,871 | 0.020497 |

Inspection confirmed the original scalar pipeline recomputed bias/precession/
nutation and Earth's state for every body at each of three derivative samples.
The new many-body API shares immutable per-sample contexts: ten bodies require
three output matrices and three Earth states, instead of thirty each. Solar
state, aberration factors and ayanamsa offset are also shared; retarded target
states remain specific to each body. Instrumented tests check reuse and paired
benchmark checksums match exactly. There is no global mutable cache.

This improves the measured many-body workload **2.85×**. The unique-instant
series API validates common options once and preserves ordering, but does not
reuse a frame across different epochs; its measured speed is effectively
unchanged. **The 100,000/s target is still unmet.** The initial bypass profile
attributed about 35 µs/call to frame work, 22 µs to light-time/relativistic work,
and 18 µs to other calculations; those were timing differences, not a sampled
call-stack profile. No model truncation, omitted speed calculation or relaxed
independent JPL bound is used to improve performance.

## Open conventions requiring review

The complete equations, defaults and sources were recorded in
[POSITIONS.md](POSITIONS.md) before code; that document forms part of SPEC.md.

- **Planet reference:** barycenter default; center is explicit and errors when
  missing. No silent substitution for Mars or the outer planetary centers.
- **True ecliptic:** IAU 2006 mean ecliptic plane with nutated equinox, obtained
  from the true-equatorial matrix and true obliquity `epsilon + deps`.
  The entire bias/precession/nutation step can be bypassed explicitly.
- **Light time:** 1e-7 s change threshold, 12 iterations; both configurable.
  Shapiro delay is not modelled. Emission/speed samples need kernel coverage.
- **Solar deflection:** finite-distance ERFA model, including Moon; omitted for
  the Sun itself and a solar-center observer. The Sun is evaluated at reception;
  limiter is explicit. Heliocentric aberration retains observer velocity but
  omits the singular solar-center potential term.
- **True node:** simultaneous geometric Moon−Earth state, instantaneous mean
  ecliptic-of-date r×v, ascending direction `(-h_y,h_x,0)`, no smoothing.
  Nodes are directions with zero range; light-time/relativistic switches are
  inapplicable. Mean node uses the published IERS/Simon polynomial via ERFA, with a
  maintainer-approved 0.5 arcsec reference bound and default nutation included.
- **Speeds:** centered full-pipeline differences at ±60 s, configurable from
  0.001 to 3600 s, with the row's delta T held fixed.
- **Ayanamsas:** default explicit anchors or optional `reference_j2000` fits,
  with provenance **fitted to a reference implementation at J2000, not published**.
  The published Lahiri Calendar Reform Committee definition remains unverified;
  the fitted value is compatibility-only and includes the reference's choices.
  A future published primary path stays distinct. No Spica-fixed substitute.
  Default nutation is off for every name; tropical is exactly zero.
- **Delta T:** the M1 published-fit default and tidal-acceleration convention
  remain unchanged. Both position and ayanamsa keys can select ConstantDeltaT.

## Reproduction and review gate

```sh
python3 -m pytest python/tests
swift test --scratch-path /tmp/nirayana-build
python3 tools/validate_vectors.py --vectors tests/vectors/positions-horizons.jsonl --report report.md
swift build -c release --scratch-path /tmp/nirayana-build
python3 bench/m2.py --probe /tmp/nirayana-build/release/NirayanaProbe --scale
```

Set `NIRAYANA_DE440` and `NIRAYANA_FULL_VECTORS` as documented in README for
full local checks. `tools/horizons_positions.py` re-extracts keys from saved
responses; `--fetch` explicitly requests fresh official data. Clean-room checks
pass. All 24 added ERFA routines are byte-identical to the pinned BSD release;
original adapters and algorithms are MIT. No excluded source was consulted.
The PR records current CI links. Nothing is merged, tagged, released or
published; M3 waits for the maintainer.
