# M1 foundation milestone

M1 adds parallel Swift/Python calendar, delta T, UT1/TT/TDB and immutable SPK
state APIs to the empty repository. It also supplies pinned data downloads,
lossless subsetting, independent JPL vectors, provenance, clean-room checks and
CI. No M2 apparent-position or later-milestone work is included.

## Validation

Local validation on 2026-09-22: **83 Python tests and 24 Swift Testing tests
passed**, including full DE440 checks. Python 3.14.6; Swift 6.3.3, Apple arm64
macOS. Both suites invoke the repository checker. The Python distribution
builds and installs; its quick start runs outside the checkout and the wheel
contains code/data licence notices. Generated time tables reproduce byte for
byte from the pinned primary data.

The same external keys run in both languages with the same results:

| Function / reference | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| Calendar / JPL Horizons | exact field mismatch | 12 | 0 | 0 | 0 |
| SPK / JPL testpo, CI subset | au | 210 | 4.4408920985006262e-16 | 5.5673781557130653e-17 | 0 |
| SPK / JPL testpo, CI subset | au/day | 202 | 6.9388939039072284e-18 | 6.9388939039072284e-18 | 0 |
| SPK / JPL testpo, full kernel | au | 5,608 | 7.1054273576010019e-15 | 2.2204460492503131e-16 | 0 |
| SPK / JPL testpo, full kernel | au/day | 5,746 | 2.0816681711721685e-17 | 6.9388939039072284e-18 | 0 |

JPL's public test guide specifies 1e-13 au or au/day. Its output prints 20
decimal places; agreement to every printed digit is not claimed. Of the
13,201 original records, 1,847 orientation/time components do not correspond
to these planetary SPK segments and are explicitly excluded. Original JPL
lines, URLs, hashes, component mappings and tolerances accompany the keys.

Cross-language checks: **1,400 geometric states / 8,400 components**, plus
**3,864 calendar dates / 15,456 delta T and ERFA time fields**, all with zero
relative difference on this host. Both calendars round-trip exactly through
the split representation. See [parity and throughput](VALIDATION-PARITY.md),
[Swift results](VALIDATION-SWIFT.md), [full JPL results](VALIDATION-SPK-FULL.md),
[CI subset results](VALIDATION-SPK.md) and [calendar results](VALIDATION-CALENDAR.md).

Two recorded Horizons Moon queries differ in direction by at most 0.001122
arcsec (position norm difference at most 2.084 m). Horizons explicitly used
DE441; these are disclosed inter-solution diagnostics, not an exact DE440
oracle or an apparent-position accuracy claim. [Query results](VALIDATION-HORIZONS.md).

## Data and performance

- Full DE440: 119,799,808 bytes; DE440s: 32,726,016 bytes. Both reside outside
  the source tree. SHA-256 and exact sizes are pinned in the downloader.
- The sole committed SPK is **4,360,192 bytes**, 1990-01-01 through 2030-01-01,
  all 14 relevant DE440 segments. It is under the 5,000,000-byte limit.
- The 1800-01-01 through 2200-01-01 app subset is **43,544,576 bytes**, retained
  outside the tree. It includes barycentres 1–9, Sun, Mercury/Venus centres,
  Moon and Earth. Additional planetary centres are not supplied by DE440.
- Full/subset bit comparisons: **45,247** states for the CI fixture and
  **439,737** for the app subset, including every retained record boundary,
  adjacent representable times, endpoints and deterministic random sampling.
- Optimized Swift single-thread raw geocentric lunar states: **414,529/s**,
  100,000 calls in 0.241238 seconds. This is a foundation benchmark.
  The required 100,000 **apparent positions/s** remains for M2/M6 validation.

## Open conventions for maintainer review

1. Exact arbitrary decimal-hour round trips use a split `JulianDate`.
   Converting to one binary64 JD necessarily rounds (about 40 microseconds
   near J2000). Scalar input/output is available with that explicit limit.
2. Delta T uses all 58 Addendum 2020 cubic segments and the pinned USNO/IERS
   monthly table, 1973-02-01 through 2026-04-01. Observed values interpolate
   linearly. The configurable historical/observed handoff defaults to the first
   observation and retains the published values without silently fitting them.
3. Ancient/future extrapolation extends the published 2016 long-term parabola.
   The default adds a constant to match the nearest data endpoint. This is an
   explicit project convention, not a new published coefficient or the paper's
   conjectural LOD oscillator. The literal unshifted parabola is selectable;
   its future join differs by about 257 seconds. Approval of the default join
   is requested during review. Scientific uncertainty dominates arithmetic
   precision outside the observed era; lunar longitude is sensitive to delta T.
4. TDB minus TT is geocentric ERFA 2.0.1 `eraDtdb`, using TT as its documented
   approximation to the date argument. No leap-second conversion is applied.
5. Raw states use J2000/ICRF-aligned axes, km and km/s. Type 3 stored velocities
   are authoritative; type 2 uses analytic differentiated Clenshaw recurrence.
   Reverse segment order defines target priority. Internal interval boundaries
   select the later record; the last endpoint selects the final record.

The repository is MIT for original code, BSD-3-Clause for the pinned ERFA
routine/headers, and retains CC-BY-4.0 attribution for published numeric
historical tables. No excluded implementation supplied code or committed numeric keys.
The validation team reports 78 exact external calendar matches (both
calendars, both directions, including weekday), zero shared 6-token code
patterns and zero shared numeric constants in its independent similarity
scan. These reports are attributed in PROVENANCE.md; the key and scan files
have not been supplied for a local rerun. NASA eclipse checks belong to
M5. These unavailable/later checks are not represented as completed.

## CI and review gate

Configured jobs: Python 3.10 and 3.13 on Ubuntu, Swift on macOS, and Swift 6.0
on Ubuntu via the official Swift container. CI uses only the committed subset;
full-range checks explicitly skip without their external data settings.
The pull request records the completed GitHub check status and links the run.

M1 ends at this pull request. The maintainer merges; M2 waits for that review.
No package, release or tag has been published.


## Validation-team follow-ups (2026-09-22)

- Added `delta_t` and `time` vector runners, with explicit model selection,
  scalar/split times, per-field reports and rejection of unknown functions.
  Calendar vectors now check optional weekday and split expected Julian days.
- Added the M2 position adapter's per-row `ConstantDeltaT` override, including
  zero and negative values. A recording backend verifies that the overridden
  `Instant` and all requested options reach the position call. The M2 science
  API is still pending; attempting real position validation fails explicitly.
- Audited the original 2016 and revised 2020 published historical tables.
  Nirayana matches 2020: 1650.393 s at year 1000.0, compared with 1467.654 s
  in 2016. The team has resolved the additional reference residual as its
  lunar tidal-acceleration adjustment: selecting −25.85 arcsec/century² gives
  the 2016 knot exactly; its −25.80 default gives 1463.504 s.
  [Full evidence and reproduction](DELTA-T-AUDIT.md): 9,880 samples,
  maximum decimal-evaluation residual 4.5031e-12 s. The model is unchanged.
- Local Python suite: **117 passed**, including 34 new runner controls and
  the existing full-kernel/full-range checks. Clean-room checks pass. External
  delta T/time/position key files have not been supplied, so these controls
  do not claim numerical validation against that team's forthcoming keys.


The open conventions now explicitly retain the published ΔT fit at
−25.85 arcsec/century² without rescaling for DE440's −25.936 value. The team's
reported effects and regenerated-key metadata are recorded in TIME.md and
PROVENANCE.md. An optional adjustment remains a future, explicitly selected
model; no code or default changed in this clarification.
