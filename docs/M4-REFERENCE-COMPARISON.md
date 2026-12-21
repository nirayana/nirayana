# M4 supplied numeric validation

## Validation set: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| position | deg (latitude) | 96 | 1.3579814411857072e-07 | 1.3579814411857072e-07 | 0 |
| position | deg (longitude) | 96 | 5.5432797125831712e-06 | 5.5432797125831712e-06 | 0 |
| rise | arcsec (altitude) | 50 | 54.319641938330236 | 54.319641938330236 | 0 |
| rise | s | 86 | 7.613602723183277 | 7.613602723183277 | 0 |
| rise | status | 174 | 0 | 0 | 0 |
| set | arcsec (altitude) | 48 | 56.56859007962565 | 56.56859007962565 | 0 |
| set | reason | 2 | 0 | 0 | 0 |
| set | s | 86 | 7.612932146120599 | 7.612932146120599 | 0 |
| set | status | 174 | 0 | 0 | 0 |

### Events moon, abs(latitude)<60: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | s | 42 | 7.613602723183277 | 7.613602723183277 | 0 |
| rise | status | 42 | 0 | 0 | 0 |
| set | s | 42 | 7.612932146120599 | 7.612932146120599 | 0 |
| set | status | 42 | 0 | 0 | 0 |

### Events moon, abs(latitude)>=60: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | arcsec (altitude) | 25 | 53.107152746866149 | 53.107152746866149 | 0 |
| rise | status | 41 | 0 | 0 | 0 |
| set | arcsec (altitude) | 23 | 53.835576774727741 | 53.835576774727741 | 0 |
| set | reason | 2 | 0 | 0 | 0 |
| set | status | 41 | 0 | 0 | 0 |

### Events sun, abs(latitude)<60: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | s | 44 | 7.5696597350390249 | 7.5696597350390249 | 0 |
| rise | status | 44 | 0 | 0 | 0 |
| set | s | 44 | 7.6002574390159339 | 7.6002574390159339 | 0 |
| set | status | 44 | 0 | 0 | 0 |

### Events sun, abs(latitude)>=60: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | arcsec (altitude) | 25 | 54.319641938330236 | 54.319641938330236 | 0 |
| rise | status | 47 | 0 | 0 | 0 |
| set | arcsec (altitude) | 25 | 56.56859007962565 | 56.56859007962565 | 0 |
| set | status | 47 | 0 | 0 | 0 |

Explicit comparison profile, applied in memory only to refracted rows: 10.0 seconds / 60.0 arcseconds. Physical options and expected numbers are unchanged; original file hashes remain verified. Default library accuracy bounds remain 2 s / 2 arcsec.

The 348 event rows contain 270 events (172 below 60 degrees, 98 altitude checks), 40 always-above, 36 always-below, and two opposite-event-only results. Tangency retests described by the maintainer are not in this file.
