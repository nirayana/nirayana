# Vector validation

## Validation set: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| position | au (distance) | 1380 | 1.9016872121468964e-07 | 9.1431591187074446e-08 | 0 |
| position | deg (latitude) | 1572 | 1.6270616063351895e-05 | 5.6838376774059896e-06 | 1 |
| position | deg (longitude) | 1572 | 0.00017824217593442881 | 6.7684137349033335e-05 | 13 |

Failing vectors:

- `probe-heliocentric-0-mercury.latitude`: 1.6270616063351895e-05 deg (latitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-0-mercury.longitude`: 0.00017824217593442881 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-0-venus.longitude`: 3.5004284711703804e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-0-mars.longitude`: 1.9298933949585262e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-1-mercury.longitude`: 6.3398044972018397e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-2-mercury.longitude`: 7.143868731418479e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-2-venus.longitude`: 3.605404282325253e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-2-mars.longitude`: 2.8394976084200607e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-3-venus.longitude`: 2.8196756375109544e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-4-mercury.longitude`: 2.0706597524622339e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-4-venus.longitude`: 3.2335315609088866e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-5-mercury.longitude`: 0.00013875093799242677 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-5-venus.longitude`: 4.5173341788995458e-05 deg (longitude), tolerance 1.388888888888889e-05
- `probe-heliocentric-5-mars.longitude`: 3.1385221177515632e-05 deg (longitude), tolerance 1.388888888888889e-05

## Informational reference rates

| Function | Unit | Count | Maximum error | 99th percentile | Beyond bounds (informational) |
| --- | --- | ---: | ---: | ---: | ---: |
| position | au/day (distance_speed) | 1380 | 8.0483703134268808e-05 | 7.2069724381928699e-05 | 854 |
| position | deg/day (latitude_speed) | 1572 | 2.1139099743244794e-05 | 1.6388431980323226e-05 | 155 |
| position | deg/day (longitude_speed) | 1572 | 0.00015655871731112825 | 5.4365953779722531e-05 | 106 |


Reference rates are informational by explicit request; truth-set rate checks remain enforced.
