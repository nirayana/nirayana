# Vector validation

## Validation set: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| position | deg (latitude) | 384 | 3.9018367375964758e-07 | 3.7879459735545851e-07 | 0 |
| position | deg (longitude) | 384 | 8.7376740367517414e-05 | 8.7375220374497076e-05 | 0 |

## Informational reference rates

| Function | Unit | Count | Maximum error | 99th percentile | Beyond bounds (informational) |
| --- | --- | ---: | ---: | ---: | ---: |
| position | deg/day (longitude_speed) | 384 | 6.7637356583105657e-05 | 6.5203067078911658e-05 | 26 |


Reference rates are informational by explicit request; truth-set rate checks remain enforced.
