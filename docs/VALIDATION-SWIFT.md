# Swift validation

Local Swift 6.3.3, arm64 Apple macOS; 24 Swift Testing tests passed.
Full DE440 and full JPL vectors were configured for this run.

## Shared fixture

| fn | units | count | maximum error | p99 error | failures |
|---|---|---:|---:|---:|---:|
| spk | au | 210 | 4.440892098500626e-16 | 5.567378155713065e-17 | 0 |
| spk | au/day | 202 | 6.938893903907228e-18 | 6.938893903907228e-18 | 0 |

## Full kernel

| fn | units | count | maximum error | p99 error | failures |
|---|---|---:|---:|---:|---:|
| spk | au | 5608 | 7.105427357601002e-15 | 2.220446049250313e-16 | 0 |
| spk | au/day | 5746 | 2.0816681711721685e-17 | 6.938893903907228e-18 | 0 |

## Calendar anchors

| fn | count | max field mismatch | p99 | failures |
|---|---:|---:|---:|---:|
| calendar | 12 | 0 | 0 | 0 |
