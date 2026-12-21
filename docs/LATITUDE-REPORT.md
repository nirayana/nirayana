# 1.1.1 per-day high-latitude solar search

The historical counts include 12 comparison files outside the public release.

**Reykjavik: 674.48 → 102.73 ms; Tromsø: 626.41 → 269.78 ms** for paired
solar rise/set across 365 days. The fixed 60° cutoff is removed. Reykjavik
now uses the careful search on **30 days**, Tromsø on **152 days**, based on
actual daily geometry. Agra stays on the same paths as 1.1.0.

## Criterion and unchanged model

The daily predictor requires finite **|cos(H₀)| < 0.9**, using the fully
apparent topocentric declination and effective centre-altitude threshold.
This keeps H₀ at least 25.84° from either meridian, where a crossing becomes
a tangency. Each root also needs the correct altitude-rate sign and a
magnitude **greater than 0.0005°/s (1.8°/hour)**. That second condition guards
against small daily altitude amplitude even when the cosine condition passes.

These checks run at **every root evaluation**, including when previous days
provide seeds. Both roots must converge within the existing tolerance and
pass the existing endpoint and separation guards. A failed condition discards
the prediction and uses the unchanged careful search for the entire day.
No daily geometry is frozen, and no accepted position is interpolated.
Kernel, ΔT, nutation, refraction, limb, horizon, root tolerances, scalar searches
and the four-status classifier are unchanged. The existing explicit `scan`
strategy remains available. The full criterion was recorded before code in
[SPEC.md](SPEC.md#111-per-day-solar-conditioning-before-implementation).

## Before/after performance

Medians of five native release Swift runs on Apple M4 Max, single thread.
Each call computes both events in 365 consecutive 86400-second UT1 windows
starting at 2025-01-01 00:00 UT1. Full DE440 is opened before timing; all daily
Instant construction and searching are inside it. Default published ΔT,
upper limb, Bennett at 1010 hPa / 10°C, sea level, zero horizon. The latitude
series uses longitude 0°. Named-city longitudes are explicit below.

| Location | Latitude | Longitude east | 1.1.0 ms | 1.1.1 ms | Predicted days | Careful days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Agra | 27.15° | 78.0081° | 194.768 | 196.111 | 276 | 89 |
| Reykjavik | 64.1466° | -21.9426° | 674.478 | 102.728 | 335 | 30 |
| Tromso | 69.6492° | 18.9553° | 626.413 | 269.780 | 213 | 152 |
| latitude-55.0 | 55° | 0° | 47.369 | 46.225 | 365 | 0 |
| latitude-57.5 | 57.5° | 0° | 47.603 | 47.155 | 365 | 0 |
| latitude-60.0 | 60° | 0° | 48.040 | 48.275 | 365 | 0 |
| latitude-62.5 | 62.5° | 0° | 667.703 | 50.124 | 365 | 0 |
| latitude-65.0 | 65° | 0° | 673.220 | 130.123 | 322 | 43 |
| latitude-67.5 | 67.5° | 0° | 654.361 | 240.680 | 249 | 116 |
| latitude-70.0 | 70° | 0° | 619.680 | 282.320 | 208 | 157 |

The 60° → 62.5° step is now 48.28 → 50.12 ms, rather than 48.04 →
667.70 ms. The increasing cost farther north reflects more individual days
with weak/grazing/absent crossings, not another all-year geographic switch.

### Window-start control

Agra’s UT-midnight windows need the careful search on 89 days: 88 have a
crossing inside the existing 600-second endpoint guard, and one has no complete
rise/set pair in the window. Sunrise lies near the window edge. Its before/after event
values and path choices are unchanged. This explains why this local baseline
differs from the maintainer’s 41.2 ms application measurement; application
window settings were not supplied. That measurement is not being reproduced
by accessing the downstream implementation.

The same three cities were also timed using **local mean midnight**, explicitly
UT midnight minus longitude/15 hours. This is a mathematical window origin,
not an inferred legal timezone or DST rule. No endpoint guard is relaxed:

| City, local-mean-midnight windows | 1.1.0 ms | 1.1.1 ms |
| --- | ---: | ---: |
| Agra | 41.089 | 42.730 |
| Reykjavik | 671.230 | 107.816 |
| Tromso | 627.605 | 276.760 |

The small Agra timing variation is overhead/noise, not different astronomy.
Raw runs, window labels, coordinates, counts and numerical audits are in
[LATITUDE-MEASUREMENTS.json](LATITUDE-MEASUREMENTS.json). Counts above use
UT-midnight windows and were instrumented in the matching Python algorithm.

## Accuracy, statuses and numerical movement

All **22 pinned files / 7,786 rows / 40,616 measured fields** were evaluated
before and after against the released 1.1.0 engine. **Zero changed residuals,
zero changed scalar split event times, zero changed statuses/reasons, zero
enforced failures.** This includes every externally supplied file and the
NASA canon comparisons. No raw vector, hash, manifest or acceptance profile
changed. [Before/after maxima](LATITUDE-VALIDATION.md) are side by side;
the existing enforced versus informational distinctions remain intact.

**Newly predicted batch roots do move.** The separate native annual audit
covers 14 sites, 5,110 days and 10,220 rise/set result slots, including Vostok,
southern 65° and both 89.5° poles. All statuses and reasons match 1.1.0 and
every root stays inside the existing one-microsecond contract:

| Site | Changed batch times vs 1.1.0 | Maximum movement, µs | Status/reason changes |
| --- | ---: | ---: | ---: |
| Agra | 0 | 0.0000000 | 0 |
| Reykjavik | 670 | 0.4486523 | 0 |
| Tromso | 426 | 0.4768154 | 0 |
| latitude-55.0 | 0 | 0.0000000 | 0 |
| latitude-57.5 | 0 | 0.0000000 | 0 |
| latitude-60.0 | 0 | 0.0000000 | 0 |
| latitude-62.5 | 730 | 0.5422351 | 0 |
| latitude-65.0 | 644 | 0.4900080 | 0 |
| latitude-67.5 | 498 | 0.4798466 | 0 |
| latitude-70.0 | 416 | 0.3753925 | 0 |
| Vostok | 169 | 0.4741807 | 0 |
| south-65 | 648 | 0.5150056 | 0 |
| north-89.5 | 0 | 0.0000000 | 0 |
| south-89.5 | 0 | 0.0000000 | 0 |

Maximum batch movement from 1.1.0 is **0.542236 µs**; maximum difference
from the careful scan across all sites is **0.576762 µs**. Agra and the
55°, 57.5° and 60° batches are bit-identical to 1.1.0. The 89.5° polar
batches also remain exact. Vostok’s newly predicted seasonal crossings move
by at most 0.474181 µs; its original published scalar/polar regressions do
not move. No physical precision is exchanged for speed.

Swift/Python annual statuses and reasons match; maximum split-time difference
is **0.500234 µs**, below the same absolute contract (and far below 1e-12
relative in Julian days). All returned annual event clearances are below
1.631e-9 degrees. These are implementation and root-residual checks, not
new independent astronomical truth keys.

## Checks and reproduction

**313 Python tests and 61 Swift tests pass**, including full DE440/testpo
and both complete NASA canons. The annual comparison also runs in macOS CI. Unit regressions verify that
Reykjavik and Tromsø can predict in March but fall back near the solstice,
Helsinki is not excluded by latitude, prior-day seeds cannot bypass current
conditioning, and both exact poles use the careful search. Existing four-status,
both `no_event` reason, Vostok and Reykjavik keys remain untouched.

From a prepared checkout, store kernels and large snapshots outside the tree:

```sh
swift build -c release --scratch-path "$BUILD_DIR"
"$BUILD_DIR/release/NirayanaProbe" "$KERNEL" --latitude-benchmark
"$BUILD_DIR/release/NirayanaProbe" "$KERNEL" --latitude-benchmark --mean-midnight
python bench/latitude.py --probe "$BUILD_DIR/release/NirayanaProbe" --kernel "$KERNEL"
python bench/adoption.py --kernel "$KERNEL" --baseline "$BEFORE_JSON" \
  --snapshot "$AFTER_JSON" --report comparison.md --title "1.1.1 key comparison"
```

The saved before binary uses released merge commit `23fc12e` with only the
new benchmark harness added. `--latitude-values` writes split-time/status
snapshots; `bench/latitude.py --before-values ... --before-timing ...
--after-timing ... --json ...` produces the combined audit. Primary-key
snapshots use `bench/adoption.py` without `--baseline` before the change.
No excluded reference source or downstream code was accessed.

1.1.1 is prepared for review only. Its local tag will identify the final
candidate commit; nothing is merged, tagged remotely or published by this work.
