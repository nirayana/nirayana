# M7 performance and adoption

The historical counts include 12 comparison files outside the public release.

**Paired sunrise + sunset for 365 days: 666.43 ms → 40.94 ms**, median of five
release Swift runs on Apple M4 Max, single thread. The **50 ms target is met**
for the documented ordinary-latitude batch. An earlier five-run optimized
measurement had a 45.45 ms median and a 48.16 ms maximum; both sets meet the
target. Timing variation is not attributed to a numerical model change.

This claim covers `riseSetSeries` at 45° N, 0° longitude with default physical
options. Independent scalar calls and polar/grazing searches retain the 1.0
algorithm. No position or angle optimization was made. The maintainer's
original application measurement was 692.7 ms versus 27.3 ms for the replaced
engine; the local benchmark does not rerun that excluded implementation.

## Profile and strategy

Before implementation, a five-second macOS sampling profile showed repeated
full apparent altitude work dominating the annual paired search. Its hourly
scan also finds altitude extrema through symmetric derivative samples and
refines roots, so the actual count was **33,039 full evaluations**, about
90.5 per day, rather than just 24. The new batch needs **1,584**, about 4.34
per day, a 95.2% reduction. Counts were instrumented independently in Python
using the same algorithm; wall times are native release Swift.

| Inclusive sampled stack | Before | After |
| --- | ---: | ---: |
| Main-thread samples | 3,615 | 3,741 |
| Full altitude calculation | 3,133 (86.7%) | 2,896 (77.4%) |
| ERFA IAU 2000A nutation | 2,146 (59.4%) | 2,106 (56.3%) |

These are inclusive sample counts from separate five-second process samples,
not additive elapsed times. The faster process completes more annual searches
within the sampling window. Nutation still dominates each full evaluation;
M7 removes evaluations rather than shortening the nutation model. Raw process
dumps stay outside the repository because they contain machine-local paths.

The first day uses the spherical hour-angle equation. Subsequent days predict
from up to six earlier rise/set offsets. Each predicted root is refined against
the **unchanged full apparent topocentric altitude**, including fresh Earth
state, light time, aberration and bias-precession-nutation. No per-day frozen
matrix, approximate coarse position, atmospheric change or interpolation of
accepted positions is used. The default remains the accurate physical model.

The fast path requires |latitude| ≤ 60°, a one-day solar window, standard
ellipsoid/rotation/solar radius, and the built-in default or constant ΔT.
Effective centre thresholds must lie within ±2°, with strong, well-separated
crossings at least 600 seconds from the edges. Otherwise it uses the original
scan. This conservative domain excludes polar/grazing degeneracy. Full guards,
refinement and convergence criteria are in [RISE-SET.md](RISE-SET.md).
The `.scan` / `"scan"` strategy explicitly restores the old batch algorithm.

## Measurements and numerical movement

| Native release workload | Before median | After median | After range, five runs |
| --- | ---: | ---: | ---: |
| Paired solar events, 365 days | 666.4308 ms | 40.9436 ms | 40.1664–41.3036 ms |
| Ascendant, 365 instants | 9.5607 ms | 8.7321 ms | 8.6673–8.7820 ms |

The angle implementation is unchanged; its small timing movement is measurement
variation. The earlier optimized sample measured 9.5273 ms. Inputs are 2025-01-01
through 365 consecutive UT1 day windows, 45° N / 0°, sea level, default published
ΔT, upper limb, Bennett at 1010 hPa / 10°C, zero horizon, full DE440. Kernel opening
is outside the timer; construction of each Instant and the full paired series
is inside. No threading or warm shared mutable cache. Raw small measurements
and checksums are in [M7-MEASUREMENTS.json](M7-MEASUREMENTS.json).

**No published value moved.** All 22 pinned files / **7,786 rows** were rerun
against the pre-change snapshot: **40,616 measured fields, zero changed residuals,
zero changed scalar split event times, zero changed statuses or reasons, and
zero enforced failures**. The comparison includes the NASA canons and all
external keys. The native Swift M4 output for all 348 supplied status rows is
also byte-for-byte identical to the saved 1.0 probe output, including times
and altitude fields. Neither vector bytes, manifests nor tolerance profiles
were changed. Before/after maxima are side by side in
[M7-VALIDATION.md](M7-VALIDATION.md); counts, maxima, P99 and failures for the
complete gate are in [M7-GATE.md](M7-GATE.md). Existing informational model
comparisons remain visibly informational, not new accuracy passes.

**The optimized batch does change split root times.** A separate 365-day audit
at five latitudes compares the prediction with the original scan:

| Latitude, longitude 0° | Changed event times | Maximum movement | Status/reason changes |
| --- | ---: | ---: | ---: |
| 0° | 730 | 0.4962814 µs | 0 |
| 45° | 730 | 0.4688761 µs | 0 |
| 60° | 730 | 0.4656179 µs | 0 |
| 64.1466° | 0 | 0 | 0 |
| −78.4645° | 0 | 0 | 0 |

All movements are below the existing 1 µs search tolerance. The maximum
ordinary-batch clearance at returned roots is 3.535×10⁻¹⁰ degrees; full
geometry is evaluated there. The changed times reflect different root
termination within the same precision contract, not a lower-accuracy mode.
Callers needing the exact previous batch result may select `scan`. Published
scalar searches keep their original termination, which is why the entire
published comparison is bit-identical. Existing actual-location Vostok and
Reykjavik regression tests, four statuses and both `no_event` reasons remain.

## API and adoption

- Added kernel-independent `Instant.earthOrientation()` /
  `Instant.earth_orientation()`: mean/true obliquity and longitude/obliquity
  nutation, degrees at TT, existing ERFA IAU 2006/2000A.
- Removed the 370-day next-eclipse cap. Any finite positive interval may be
  requested, provided the whole interval and necessary probes fit the kernel.
  The search still enumerates the requested interval before returning the
  first event; this is not an unbounded search beyond kernel coverage.
- Confirmed whole-sign cusps and `eventAltitude` were already public in 1.0;
  documented and tested their consumer contract. Centre altitude is geometric;
  clearance includes selected limb and horizon/refraction.
- Clarified reserved `conventions.model` failures and the correct metadata
  location. Unknown functions and invalid selectors continue to fail loudly.
- Added [ADOPTION.md](ADOPTION.md), with call mapping, semantic differences,
  the attributed seven-chart integration results, and the release-build warning.
  README accuracy claims distinguish matched JPL data, fallback differences,
  ERFA verification, and narrower celestial/house-system scope.

The 100,000 positions/s series target is closed as **measured, not met**. The
maintainer's actual 10-body × 365-instant sidereal workload was 39.3 ms against
43.9 ms, already at parity; optimizing that synthetic target is not M7 scope.
No new houses, fixed stars or asteroids.

## Verification and reproduction

Local checks: **302 Python tests pass with no skips**, using full DE440 and
the restored full-testpo input. All **60 Swift tests** passed, including the
full NASA canons; the restored 11,354-component JPL full-testpo check also
passed. All three post-guard Swift adoption tests pass. Native release
Swift/Python parity for the new batch checks 730 events (maximum difference
8.403 ns), plus 12 public orientation values at 1800/2000/2200 (exact).
That parity check is now in CI. iOS 18 arm64 device and simulator library builds
pass. A local 1.1.0 Python wheel builds, installs separately and passes a public
API/data smoke test. Source/header/size and whitespace checks pass.

Run from the repository with a prepared Python environment and a verified
full DE440 stored outside it; substitute the local binary and kernel paths:

```sh
swift build -c release --scratch-path "$BUILD_DIR"
"$BUILD_DIR/release/NirayanaProbe" "$KERNEL" --adoption-benchmark
"$BUILD_DIR/release/NirayanaProbe" "$KERNEL" --adoption-audit
python bench/adoption_parity.py --probe "$BUILD_DIR/release/NirayanaProbe"
python tools/release_gate.py --kernel "$KERNEL" --report gate.md
python bench/adoption.py --kernel "$KERNEL" --baseline "$BEFORE_JSON" \
  --snapshot "$AFTER_JSON" --report comparison.md
```

For the baseline snapshot, use released commit
`2b37a325c20cf92f602a889d7b7d727baabc1164` with only the benchmark/audit harness
added; no engine changes. The snapshot tool without `--baseline` records the
pre-change measurements. Use the same environment for both. To profile, run
`NirayanaProbe "$KERNEL" --profile-events` and sample its PID for five seconds
with macOS `sample`; stop that workload after capture. Regression snapshots
are implementation comparisons, never independent truth keys.

1.1.0 is prepared for maintainer review only. The local candidate tag points
to the final M7 commit and is not pushed. No PR is merged and no registry or
GitHub release is published by this work; the maintainer confirms release.
