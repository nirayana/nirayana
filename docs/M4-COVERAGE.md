# M4 kernel coverage audit

Actual headers and byte sizes, reproduced by `tools/coverage_report.py`. Native bounds are closed TDB intervals; internal light-time/rate/event probes must also fit. No analytic fallback.

| Kernel | Bytes | SHA-256 | Native supported TDB range |
| --- | ---: | --- | --- |
| de440s.bsp | 32,726,016 | `c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2` | 1849-12-26 00.000000000h TDB (JD 2396752.500000000) through 2150-01-22 00.000000000h TDB (JD 2506352.500000000) |
| de440.bsp | 119,799,808 | `a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5` | 1549-12-31 00.000000000h TDB (JD 2287184.500000000) through 2650-01-25 00.000000000h TDB (JD 2688976.500000000) |
| de440-1800-2200.bsp | 43,544,576 | `5f8227e8e97cedb9135f509f7babe68f8aa7caf1c971fd751e608071e17e5745` | 1800-01-01 00.000000000h TDB (JD 2378496.500000000) through 2200-01-01 00.000000000h TDB (JD 2524593.500000000) |
| de440-test.bsp | 4,360,192 | `cbc88f8bd02763f39e776b8c51e961d2a70f4a597375adf8a67d7c300fb38c5d` | 1990-01-01 00.000000000h TDB (JD 2447892.500000000) through 2030-01-01 00.000000000h TDB (JD 2462502.500000000) |

The 1800–2200 subset uses the same 14 targets as the pinned DE440 kernel, losslessly copied by `tools/subset_spk.py`. Only the 4,360,192-byte CI subset is committed.
