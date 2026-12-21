# M6 release readiness

The historical counts include 12 comparison files outside the public release.

M6 preserves every external key. Release CI explicitly selects pinned full
DE440 because 190 older JPL position rows at 1800/2200 exceed DE440s. The
supplied reference team's files do fit DE440s; the extra requirement comes
from the existing project-generated Horizons file. PR CI stays offline with
the committed subset. A complete local run passes all 7,786 rows, while an
explicit short-kernel run correctly fails on those 190 rows without fallback.

## Validation and packaging

| Check | Result |
| --- | --- |
| All external key files | 22 pinned files, 7,786 completed rows, zero skipped; zero enforced failures with full DE440 |
| Deliberate DE440s coverage check | Nonzero exit: 7,596 completed, 190 omitted, explicit full-kernel requirement; no fallback |
| Offline PR tier | 4,039 evaluated rows, 3,747 outside subset; explicitly not a release pass |
| No-kernel positive path | 2,015 rows including ΔT, sidereal time and angles run with no kernel path present |
| Kernel-independent constructor trap | All 1,047 supplied ΔT/time/angle rows run while both kernel constructors are replaced by a test failure |
| Python | 289 tests pass with full DE440 / full JPL testpo inputs, including 13 release-tool tests |
| Swift | 57 tests pass, including full-kernel accuracy, eight-task concurrency and immutable-storage checks |
| iOS | arm64 device and arm64 simulator, deployment iOS 18; library builds with SDK 26.5 / Swift 6.3.3, no signing |
| Python distribution | Local 1.0.0 wheel built, installed separately and smoke-tested with packaged ΔT data and the small kernel; nothing uploaded |
| Source policy | Clean-room/header/dependency/size checks and whitespace checks pass |

[The full release table](M6-VALIDATION.md) lists counts, maximum, P99 and
failures by function/unit, separating informational differences. The
[gate contract](RELEASE-GATE.md) records every comparison profile. The
M5 independent-reference gap is closed: 375 event comparisons with exact
counts/types and maximum TT residuals 8.685927 s solar, 4.668442 s lunar.
Original supplied files and their hashes remain unchanged.

Post-optimization language checks: M2's 1,152 cases × seven values and 460
fitted-anchor values are exact; M3's 5,808 cases have maximum relative error
1.4103×10⁻¹⁶; M4's 636 rows / 2,292 numeric values reach 1.0607×10⁻¹⁵;
M5's 13 CI windows / 239 events / 956 values are exact. All are inside 10⁻¹².
These checks establish agreement between implementations, not independent
scientific truth. Full primary truth checks run in both language suites.

## Profile and measured improvement

The pre-change five-second macOS sampling run used 300,000 complete default
lunar calls, with full rates. Of 3,780 main-thread samples, 1,712 (45.3%) were
under ERFA nutation and 1,524 (40.3%) under SPK state work; 769 (20.3%) were
inside segment evaluation, a subset of SPK work. These are sampled inclusive
stacks, not independent exact elapsed-time accounting. The raw process dump
was kept outside the repository because it contains machine-local paths.

The change indexes immutable segments by target once, preserves last-covering-
segment priority, skips redundant membership checks only for internally
selected segments, and decodes a Swift coefficient record in one buffer
access. Public validation, polynomial operation order, frame models, rate
samples and all apparent corrections are unchanged. Python uses the same
indexing and already decoded a whole record at once. There is no shared
mutable cache, interpolation, reduced nutation or fitted position correction.

| Full workload | Before | After, median of three runs |
| --- | ---: | ---: |
| Default scalar Moon | 14,060 positions/s | 17,157 positions/s |
| Many bodies at one instant, batch | 44,624 positions/s | 72,776 positions/s |
| One body across distinct instants, batch | 14,031 positions/s | 17,306 positions/s |

All nine position-workload checksums, including diagnostic modes, are
bit-identical before and after the change. The **100,000 apparent positions/s
target is not met**, including in either batch pattern. Unique instants still
require full IAU orientation and independent observer geometry. Changing that
with interpolation would require an explicit accuracy contract, which this
release does not introduce. The baseline is one controlled run; the final
numbers are medians, so speedup ratios are descriptive, not statistical bounds.

Final single-threaded figures also include 74,655 charts/s, 0.653358 s for
365 paired Sun rise/set days, 0.011813 s for both eclipse kinds in one year,
and 1.247363 s for both over a century. No chart/event/eclipses throughput
target was specified. The [complete benchmark](M6-PERFORMANCE.md) includes
all workloads and raw JSON. Run it with `bench/release.py`; kernel loading is
outside the timed workload. These are local arm64 measurements, not iPhone
latency promises.

## Adoption and release state

[CONVENTIONS.md](CONVENTIONS.md) is the adoption table and known-divergence
register, including all three investigated reference-side findings.
[KERNELS.md](KERNELS.md) gives sizes, dates, subset commands and measured memory.
The exact retained coefficient buffer is 4,360,192 bytes for the test kernel;
the observed process-resident increase includes runtime and allocator costs.

This branch starts at main `0e4000a5701ccec0834b5de65dc99ebbf7facffc` and does
not merge or push main. Registry publication and pushing any version tag
remain explicitly unauthorized. A tag on current main identifies the merged
M1–M5 engine, not this unmerged M6 work; that distinction must be reviewed
before the maintainer confirms a tag push.

Local annotated tag `1.0.0` is prepared at
`0e4000a5701ccec0834b5de65dc99ebbf7facffc` (current `origin/main`, M1–M5).
It has not been pushed. Its annotation explicitly excludes unmerged M6 work;
this is not a claim that main already contains the release gate or optimized
SPK implementation. The maintainer must review the target before authorizing
any tag push, especially after merging M6.
