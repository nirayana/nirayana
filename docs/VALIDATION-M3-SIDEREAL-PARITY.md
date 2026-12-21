# M3 language parity and performance

5,808 cases: 1850, 2000 and 2145; both equinoxes and solstices; four daily
hours; eleven latitudes through ±89°; tropical and all five fitted ayanamsas,
both sidereal conventions, with/without ayanamsa nutation; constant ΔT 0, −1, 64 and 6,400 seconds.
These are language comparisons, not independent scientific keys.

| Field | Count | Maximum relative error | P99 | Failures > 1e-12 |
| --- | ---: | ---: | ---: | ---: |
| Ascendant | 5808 | 1.4102818629241291e-16 | 0 | 0 |
| MC | 5808 | 0 | 0 | 0 |
| ARMC | 5808 | 0 | 0 | 0 |
| GMST | 5808 | 0 | 0 | 0 |
| GAST | 5808 | 0 | 0 | 0 |
| cusps | 69696 | 0 | 0 | 0 |

Swift optimized, single-threaded, arm64. Each measurement evaluates
500 distinct two-hour windows, 121 one-minute instants per window (60,500 angles).
Includes Instant construction, full IAU 2006/2000A, Ascendant/MC/ARMC, all
twelve cusps and result allocation. Kernel opening is outside the timed region.
Scalar and batch checksums agree exactly. No M3 throughput target is specified.

| Latitude | Mode | Angles/s | Seconds |
| ---: | --- | ---: | ---: |
| 27.15 | scalar | 74,339 | 0.813835 |
| 27.15 | batch | 73,463 | 0.823546 |
| 85 | scalar | 73,987 | 0.817716 |
| 85 | batch | 73,591 | 0.822114 |

The batch validates the location and computes its latitude trigonometry once.
Every distinct instant still requires a full orientation; no time interpolation or
mutable cache is used. M2 position-series optimization remains deferred to M6.
