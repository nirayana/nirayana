# JPL Horizons geometric Moon spot checks

Recorded GET query and complete response: `tests/references/horizons-moon.json`.
TDB epochs; Moon minus Earth; ICRF axes; geometric vectors; km and km/s.
Horizons reports **DE441** while this project evaluates **DE440**. These
are diagnostic differences between solutions, not a strict DE440 oracle.

| TDB JD | Position norm difference (m) | Velocity norm difference (km/s) | Direction difference (arcsec) |
| --- | ---: | ---: | ---: |
| 2451545.0 | 0.67292886 | 1.73329973e-09 | 0.000344726698 |
| 2460000.5 | 2.0830524 | 5.63441019e-09 | 0.0011218599 |

No apparent-position tolerance is claimed by this geometric M1 check.
