# Vector validation

## Validation set: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| ayanamsa | arcsec | 230 | 0.0010049504908238305 | 0.0010049504908238305 | 0 |

All 230 rows also pass in Swift with the same maximum error. Tests confirm
that the compatibility profile and the explicit anchors embedded in every
row agree exactly. Mean anchors use JD 2451545.0 TT; per-row ConstantDeltaT
sets the evaluation instant. Ayanamsa calculations require no SPK kernel.

Provenance: **fitted to a reference implementation at J2000, not published**.
See [exact constants and verified source hashes](AYANAMSA-ANCHORS.md).
