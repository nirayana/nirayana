# M5 eclipse milestone report

**M6 follow-up:** the supplied independent reference keys now also pass: 375
event comparisons, exact counts/types, maximum TT error 8.685927 s solar and
4.668442 s lunar. [Local rerun](M5-REFERENCE.md). This closes the secondary
validation gap described in the historical M5 report below.


M5 adds strictly-after global solar/lunar eclipse searches and ordered range enumeration in Swift and Python. Geometry comes from DE440; runtime code never reads the NASA catalogues. The primary validation reference is Espenak and Meeus’s Five Millennium Canons. M6 has not started.

## Enumeration and accuracy

The complete DE440s range is 1849-12-26 through 2150-01-22 TDB. Searches reserve 1000 seconds at kernel endpoints for numerical probes; validation uses a 1001-second margin and verifies that the published canon has no events in those margins. This includes the lunar eclipse on 2150-01-13, beyond a simple 1850–2149 calendar-year run.

**683 solar and 698 lunar eclipses: exact counts, exact types, no missing or extra events.** All comparisons are in **TT**, using the canon’s published TD directly. No ΔT conversion enters the 60-second accuracy comparison.

| Kind | Type | Count | Maximum TT error (s) | P99 (s) | Type failures | Time failures (>60 s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Solar | Annular | 228 | 0.610 | 0.570 | 0 | 0 |
| Solar | Hybrid | 18 | 0.460 | 0.460 | 0 | 0 |
| Solar | Partial | 233 | 0.600 | 0.590 | 0 | 0 |
| Solar | Total | 204 | 0.570 | 0.520 | 0 | 0 |
| Lunar | Partial | 209 | 5.280 | 5.070 | 0 | 0 |
| Lunar | Penumbral | 254 | 15.370 | 14.590 | 0 | 0 |
| Lunar | Total | 235 | 1.550 | 1.290 | 0 | 0 |

No eclipse disagrees with the canon on count, type or the requested time bound. Lunar residuals are reported without fitting a correction. No M5 keys from the secondary reference implementation have been supplied; no secondary result is claimed.

[Full enumeration](M5-CANON.md), [604 shared range vectors](M5-VECTORS.md), [Swift/Python parity](M5-PARITY.md). The shared runner independently checks 302 windows per kind and reports type/time by kind. Its source labels preserve independent truth versus any future reference-derived keys.

## Algorithm and conventions

- Solar greatest eclipse minimizes the distance between Earth’s centre and the Moon–Sun shadow axis. Lunar maximum minimizes the distance between the Moon’s centre and the anti-solar axis. Longitude conjunction only brackets candidates.
- Every new/full Moon is examined on a two-day absolute TT grid, followed by shadow-distance refinement. There is no one-event-per-season assumption. Returned times are canonical centiseconds; range membership is (start,end]. Repeated next-after calls advance without skipping the next event.
- Hybrid classification examines the cone’s signed radius along the central track, including entry/exit and interior extrema. The shallow 1986-10-03 hybrid is a full-data regression; its near-zero cone makes the exact tangent-cone factor significant.
- Default Danjon lunar shadows use NASA’s published rounded 1.01 factor. Chauvenet’s 1.02 and the 0.998340 mean-radius correction are selectable. Published boundary cases in 1856, 1864, 1872, 1882, 1900, 1951, 1988, 2016 and 2042 are tested for presence and type.
- Centre of mass is the default, with explicit small ecliptic centre offsets. Eclipse radii are Sun 696000 km, Earth 6378.137 km with flattening 1/298.257223563, Moon 1738.0908063412 km (lunar/penumbral) and 1736.6455204969998 km (solar umbral). These remain parameters.
- Light-time and ERFA aberration are enabled; solar deflection is disabled for the shadow construction. Central solar intersections use an oblate ellipsoid; noncentral overlap uses its radial projected limb. Lunar shadows follow the stated circular published prescription. Terrain, local eclipse circumstances, gamma and magnitude are outside this implementation.
- Both scientific APIs retain typed coverage errors, including internal light-time and contact probes. A short empty next-search returns nil/None; it does not imply absence outside that explicit window. Angles/sidereal time retain their kernel-independent M4 behaviour.

Open conventions: the explicit rounded solar radius; NASA’s older penumbral k=0.2725076 versus the canon Besselian table’s k=0.272488; mean circular lunar shadow factors versus an atmospheric model; centre offsets and smooth limbs. The selected defaults meet the requested enumeration/type gates. Published historical ayanamsa definitions and position-series throughput remain prior open work for M6, unchanged here.

## Language parity and tests

45 range/convention windows, 1,561 eclipse results and 6,244 numeric comparisons: **maximum Swift/Python relative error 0**, versus the 1e-12 requirement; counts and types match exactly. This covers the full DE440s event set plus shadow-rule, flattening, centre-offset and scan-step variants.

**276 Python tests pass locally. 55 Swift tests pass** (54 in the full-data suite plus the subsequently added shared-vector contract test). Independent M1–M4 regressions, catalogue/hash reproducibility, typed errors, exact interval boundaries, next-after walks, TT-label independence, and the July 2000 three-eclipse sequence are covered. CI runs the small-kernel catalogue range and M5 parity in addition to M1–M4 checks.

## Single-threaded Swift performance

Local arm64 macOS; Apple Swift 6.3.3; release build; DE440s. Three runs per case, median shown. Windows begin 2000-01-01 UT1 and end 2001-01-01 or 2100-01-01 UT1 using the default ΔT model. Kernel opening is excluded; enumeration, classification, result construction and UT1 conversion are included. The 100-year window differs from the canon’s 1901–2000/2001–2100 century partition, hence different counts.

| Kind | Years | Events | Median seconds | Minimum | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| solar | 1 | 4 | 0.013965 | 0.012233 | 0.017562 |
| solar | 100 | 226 | 1.232261 | 1.230197 | 1.237764 |
| lunar | 1 | 2 | 0.011828 | 0.011363 | 0.012469 |
| lunar | 100 | 228 | 1.044133 | 1.042135 | 1.051574 |
| both | 1 | 6 | 0.017381 | 0.017236 | 0.017591 |
| both | 100 | 454 | 1.876825 | 1.868012 | 1.885294 |

A year of both eclipse kinds takes about 17 ms on this machine; a century takes about 1.88 s and should be treated as a longer computation in a launch path. This milestone does not change the deferred position-series performance work.

## Reproduction and provenance

```sh
python tools/canon_eclipses.py --kernel "$KERNEL_PATH" --full-coverage --report /tmp/m5-canon.md
python tools/validate_vectors.py --kernel "$KERNEL_PATH" --vectors tests/vectors/eclipses-canon.jsonl --report /tmp/m5-vectors.md
python bench/m5.py --probe "$PROBE_PATH" --kernel "$KERNEL_PATH" --full --benchmark --report /tmp/m5-parity.md
```

Use DE440s for the native-range report. The preserved eight NASA century tables and two convention pages have URL/SHA-256 records in `tests/data/canon/sources.json`. NASA numerical credit: **Eclipse Predictions by Fred Espenak (NASA’s GSFC)**. [SPEC](SPEC.md) and [PROVENANCE](PROVENANCE.md) identify all algorithms and sources.

The branch `m5-eclipses` starts from accepted M4 head `07ba95c8ee76be1e2ea7d0d4962a637214329b7f`. At branch creation main still held the scaffold, so the PR into main includes the unmerged milestone ancestry. No merges, releases, package publication or M6 work were performed.

- [x] Clean-room attestation: no excluded implementation, port, wrapper or derived astrology source read, searched for, installed or copied.
- [x] Only origin was fetched; no additional repository or remote was used.
- [x] First-party code is original MIT with SPDX headers; vendored ERFA is unchanged.
- [x] Only the existing small CI SPK is tracked; full kernels and build products stay outside the repository.
- [x] Expected numerical values come from NASA’s published tables; no fitted eclipse constants.
