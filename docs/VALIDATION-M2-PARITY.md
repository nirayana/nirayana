# M2 language parity and performance

Synthetic explicit anchor 23° at J2000 tests parameter propagation; it is
not a historical Lahiri definition or a scientific reference key.

| Field | Count | Maximum relative error | P99 | Failures > 1e-12 |
| --- | ---: | ---: | ---: | ---: |
| longitude | 1152 | 0 | 0 | 0 |
| latitude | 1152 | 0 | 0 | 0 |
| distance | 1152 | 0 | 0 | 0 |
| longitude speed | 1152 | 0 | 0 | 0 |
| latitude speed | 1152 | 0 | 0 | 0 |
| distance speed | 1152 | 0 | 0 | 0 |
| ayanamsa | 1152 | 0 | 0 | 0 |

Swift optimized, single-threaded, 10,000 calls per mode; architecture arm64.
Default measurements include construction of Instant, all apparent steps,
both central speed samples and all six public result fields. Batch calls share immutable contexts; no global cache.

| Mode | Calls/s | Seconds |
| --- | ---: | ---: |
| default_moon | 13,667 | 0.731713 |
| default_mix | 14,434 | 0.692824 |
| no_frame | 26,140 | 0.382561 |
| geometric | 56,689 | 0.176401 |
| time_only | 487,871 | 0.020497 |
| scalar_same_instant | 15,143 | 0.660359 |
| batch_same_instant | 43,130 | 0.231857 |
| scalar_series | 13,722 | 0.728748 |
| batch_series | 13,573 | 0.736748 |

`default_moon` evaluates the Moon; `default_mix` cycles through all ten material bodies.
`no_frame` bypasses the entire bias-precession-nutation stage;
`geometric` also disables light time, deflection and aberration.
These controlled bypasses localize cost; they are not alternate accuracy benchmarks.
The 100,000 apparent positions/s target applies to the full default pipeline.
`scalar_same_instant` and `batch_same_instant` evaluate ten bodies at each of 1,000 instants.
`scalar_series` and `batch_series` evaluate the Moon at 10,000 distinct instants.
All four include Instant construction and full rates; paired checksums must match exactly.
The many-body batch computes three output matrices and three observer states per instant
instead of thirty of each. Unique series instants require fresh contexts.

Python CLI single run: 50,000 JSONL rows / 300,000 measurements,
including input parsing and report output, in 13.743 s (3,638 rows/s).
This repeats recorded independent keys to test runner scale; it does not
claim 50,000 distinct independent astronomical epochs.

## Compatibility anchor follow-up

The optimized Swift/Python probe also checks all 230 supplied ayanamsa epochs
with and without nutation: **460 values agree exactly**, maximum relative
error zero. The original 8,064 comparisons still agree exactly. The follow-up
benchmark measured 43,141 positions/s for many-body batches (the table above
retains the prior 43,130/s baseline and its 50,000-row scale run).

Provenance: **fitted to a reference implementation at J2000, not published**.
The independent reference residuals are in
[VALIDATION-AYANAMSA-REFERENCE.md](VALIDATION-AYANAMSA-REFERENCE.md); numerical
language equality is distinct from agreement with that external reference.
