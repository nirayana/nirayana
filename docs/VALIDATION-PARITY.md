# M1 cross-language and throughput validation

| Function | States | Components | Maximum relative error | P99 | Failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| SPK Swift/Python | 1400 | 8400 | 0 | 0 | 0 |

| Function | Dates | Compared fields | Maximum relative error | P99 | Failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calendar exact round trip and language parity | 3864 | day, hour, weekday | 0 | 0 | 0 |
| Delta T and ERFA time parity | 3864 | 15456 | 0 | 0 | 0 |

Swift optimized geocentric lunar **geometric SPK states**: 414,529/s; 100,000 calls in 0.241238 s; checksum -49103786.188983843.

This measures M1 raw-state evaluation, not the M2 apparent-position pipeline. The 100,000 apparent positions/s requirement remains unmeasured.

Measured 2026-09-22, Apple arm64 macOS, Swift 6.3.3 release optimization,
single thread; Python 3.14.6 and pyerfa 2.0.1.5 (ERFA 2.0.1).
Reproduce with `swift build -c release --scratch-path /tmp/nirayana-build`
and `python bench/run.py /tmp/nirayana-build/release/NirayanaProbe tests/data/de440-test.bsp`.
