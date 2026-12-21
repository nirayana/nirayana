# M6 measured Swift release performance

Single-threaded optimized Swift, arm64. Three runs per workload; median elapsed time.
No engine benchmarks run concurrently. Positions include Instant construction, all apparent corrections,
both finite-difference samples and all six fields. The 100,000/s target uses these complete calls.

| Workload | Count | Median seconds | Throughput |
| --- | ---: | ---: | ---: |
| default_moon | 10000 positions | 0.582869 | 17,157/s |
| default_mix | 10000 positions | 0.536348 | 18,645/s |
| scalar_same_instant | 10000 positions | 0.520558 | 19,210/s |
| batch_same_instant | 10000 positions | 0.137407 | 72,776/s |
| scalar_series | 10000 positions | 0.578179 | 17,296/s |
| batch_series | 10000 positions | 0.577823 | 17,306/s |
| Angles 27.15°, scalar | 60500 charts | 0.810390 | 74,655/s |
| Angles 27.15°, batch | 60500 charts | 0.818894 | 73,880/s |
| Angles 85.0°, scalar | 60500 charts | 0.810153 | 74,677/s |
| Angles 85.0°, batch | 60500 charts | 0.811953 | 74,512/s |
| Annual sun rise + set, 45° | 365 days | 0.653358 | 558.7 days/s |
| Annual moon rise + set, 45° | 365 days | 0.772375 | 472.6 days/s |
| 1-year solar eclipse enumeration | 4 events | 0.007396 | 135.2 years/s |
| 1-year lunar eclipse enumeration | 2 events | 0.007860 | 127.2 years/s |
| 1-year both eclipse enumeration | 6 events | 0.011813 | 84.7 years/s |
| 100-year solar eclipse enumeration | 226 events | 0.841490 | 118.8 years/s |
| 100-year lunar eclipse enumeration | 228 events | 0.737383 | 135.6 years/s |
| 100-year both eclipse enumeration | 454 events | 1.247363 | 80.2 years/s |

Position throughput remains below 100,000/s: target **not met**. No interpolation or truncated nutation model is used.
Many-body batches reuse three frame matrices and observer states per instant. A series of distinct instants
still needs new orientation and observer geometry. All paired scalar/batch checksums match exactly.

Storage probe (one process, bytes; process growth includes Foundation, code pages and allocator retention):
```json
{
  "checksum": 223.32375093722897,
  "coefficient_bytes": 4360192,
  "resident_after_bytes": 15253504,
  "resident_before_bytes": 5980160,
  "resident_growth_bytes": 9273344,
  "segments": 14,
  "storage": "immutable copy, not memory-mapped"
}
```

Retained coefficient bytes are exact. Process resident growth is not the size of the Ephemeris value alone.
Opening uses an immutable copy, not mmap; temporary opening allocations can include two kernel-sized buffers.
