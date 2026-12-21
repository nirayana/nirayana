# Release gate

The historical counts include 12 comparison files outside the public release.

Inventory: 22 pinned files, 7786 rows. No files excluded.

Comparison profiles are recorded in the manifest and docs/RELEASE-GATE.md; informational differences are not accuracy passes. Raw files and expected values are unchanged.

No-kernel positive path: 2015 rows evaluated with a nonexistent kernel path.
Kernel: `de440.bsp`, SHA-256 verified; JD 2.28718e+06 through 2.68898e+06.

| Function | Unit | Mode | Measurements | Max error | P99 | Beyond bound | Failures |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| angles | arcsec (armc) | enforced | 1080 | 0.00154143219788 | 0.00154143219788 | 0 | 0 |
| angles | arcsec (ascendant) | enforced | 1080 | 0.0537796487151 | 0.00342825354664 | 0 | 0 |
| angles | arcsec (cusp) | enforced | 9936 | 0 | 0 | 0 | 0 |
| angles | arcsec (mc) | enforced | 1080 | 0.00142590640735 | 0.00142590640735 | 0 | 0 |
| angles | normalization status | enforced | 1 | 0 | 0 | 0 | 0 |
| angles | status | enforced | 3 | 0 | 0 | 0 | 0 |
| angles | status | informational | 1 | 1 | 1 | 1 | 0 |
| ayanamsa | arcsec | enforced | 230 | 0.00100495049082 | 0.00100495049082 | 0 | 0 |
| calendar | field mismatch | enforced | 90 | 0 | 0 | 0 | 0 |
| delta_t | s | informational | 31 | 231.541328398 | 231.541328398 | 21 | 0 |
| lunar_eclipse | count | enforced | 306 | 0 | 0 | 0 | 0 |
| lunar_eclipse | s TT (partial) | enforced | 260 | 5.2799999714 | 5.07000005244 | 0 | 0 |
| lunar_eclipse | s TT (penumbral) | enforced | 324 | 15.3699998856 | 14.4600000382 | 0 | 0 |
| lunar_eclipse | s TT (total) | enforced | 303 | 1.55000019074 | 1.28999996185 | 0 | 0 |
| lunar_eclipse | type (partial) | enforced | 260 | 0 | 0 | 0 | 0 |
| lunar_eclipse | type (penumbral) | enforced | 324 | 0 | 0 | 0 | 0 |
| lunar_eclipse | type (total) | enforced | 303 | 0 | 0 | 0 | 0 |
| position | au (distance) | enforced | 2063 | 1.90168721215e-07 | 8.59572999445e-08 | 0 | 0 |
| position | au (distance) | informational | 960 | 0.000275105285361 | 0.000221721153764 | 52 | 0 |
| position | au/day (distance_speed) | enforced | 665 | 2.61128449593e-10 | 2.32635881912e-10 | 0 | 0 |
| position | au/day (distance_speed) | informational | 2340 | 8.04837031343e-05 | 7.30997643369e-05 | 854 | 0 |
| position | deg (latitude) | enforced | 2735 | 1.62706160634e-05 | 4.65989442011e-06 | 0 | 0 |
| position | deg (latitude) | informational | 1152 | 0.000527774710362 | 0.000210947367651 | 0 | 0 |
| position | deg (longitude) | enforced | 2735 | 0.000178242175934 | 6.18458276449e-05 | 0 | 0 |
| position | deg (longitude) | informational | 1152 | 0.0124811164715 | 0.00485394485108 | 68 | 0 |
| position | deg/day (latitude_speed) | enforced | 665 | 7.73964843997e-07 | 6.44312911968e-07 | 0 | 0 |
| position | deg/day (latitude_speed) | informational | 2724 | 0.000410940893696 | 8.81103039209e-05 | 155 | 0 |
| position | deg/day (longitude_speed) | enforced | 665 | 6.59733199314e-07 | 5.78966977471e-07 | 0 | 0 |
| position | deg/day (longitude_speed) | informational | 3108 | 0.0126235168427 | 0.00249826630112 | 190 | 0 |
| rise | arcsec (altitude) | enforced | 92 | 54.3196419383 | 54.3196419383 | 0 | 0 |
| rise | s | enforced | 140 | 7.61360272318 | 7.56965973504 | 0 | 0 |
| rise | status | enforced | 270 | 0 | 0 | 0 | 0 |
| set | arcsec (altitude) | enforced | 90 | 56.5685900796 | 56.5685900796 | 0 | 0 |
| set | reason | enforced | 2 | 0 | 0 | 0 | 0 |
| set | s | enforced | 140 | 7.61293214612 | 7.60025743902 | 0 | 0 |
| set | status | enforced | 270 | 0 | 0 | 0 | 0 |
| sidereal_time | s | enforced | 580 | 2.37640115586e-05 | 2.37640115586e-05 | 0 | 0 |
| solar_eclipse | count | enforced | 306 | 0 | 0 | 0 | 0 |
| solar_eclipse | s TT (annular) | enforced | 284 | 3.79333978892 | 3.62729209661 | 0 | 0 |
| solar_eclipse | s TT (hybrid) | enforced | 24 | 3.4978519082 | 3.4978519082 | 0 | 0 |
| solar_eclipse | s TT (partial) | enforced | 291 | 8.68592703342 | 7.9183589816 | 0 | 0 |
| solar_eclipse | s TT (total) | enforced | 270 | 2.63160270453 | 2.40464037657 | 0 | 0 |
| solar_eclipse | type (annular) | enforced | 284 | 0 | 0 | 0 | 0 |
| solar_eclipse | type (hybrid) | enforced | 24 | 0 | 0 | 0 | 0 |
| solar_eclipse | type (partial) | enforced | 291 | 0 | 0 | 0 | 0 |
| solar_eclipse | type (total) | enforced | 270 | 0 | 0 | 0 | 0 |
| spk | au | enforced | 210 | 4.4408920985e-16 | 5.56737815571e-17 | 0 | 0 |
| spk | au/day | enforced | 202 | 6.93889390391e-18 | 6.93889390391e-18 | 0 | 0 |

Rows: 7786 expected, 7786 completed, 0 skipped/not completed.
Enforced measurement failures: 0. Execution/integrity errors: 0.

PASS — complete release gate
