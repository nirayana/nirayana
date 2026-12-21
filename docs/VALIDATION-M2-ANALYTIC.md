# Vector validation

## Validation set: parity

| Function | Unit | Count | Maximum error | 99th percentile | Beyond accuracy bounds (descriptive) |
| --- | --- | ---: | ---: | ---: | ---: |
| position | au (distance) | 960 | 0.00027510528536112133 | 0.00022172115376406509 | 52 |
| position | au/day (distance_speed) | 960 | 8.0439256216234718e-05 | 7.4568539070768609e-05 | 0 |
| position | deg (latitude) | 1152 | 0.00052777471036202783 | 0.00021094736765103761 | 0 |
| position | deg (longitude) | 1152 | 0.012481116471519726 | 0.0048539448510780403 | 68 |
| position | deg/day (latitude_speed) | 1152 | 0.00041094089369586584 | 0.00013893501223394278 | 0 |
| position | deg/day (longitude_speed) | 1152 | 0.012623516842742745 | 0.0046580208796483946 | 58 |


Parity is descriptive; accuracy bounds do not determine pass/fail.

| Field | Count | P50 | P90 | P99 | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| position au (distance) | 960 | 4.41150903363e-07 | 4.83579762687e-05 | 0.000221721153764 | 0.000275105285361 |
| position au/day (distance_speed) | 960 | 2.88681737466e-06 | 4.14878792174e-05 | 7.45685390708e-05 | 8.04392562162e-05 |
| position deg (latitude) | 1152 | 7.26967587217e-06 | 6.16210840199e-05 | 0.000210947367651 | 0.000527774710362 |
| position deg (longitude) | 1152 | 3.56563925266e-05 | 0.00045463468021 | 0.00485394485108 | 0.0124811164715 |
| position deg/day (latitude_speed) | 1152 | 3.20901940536e-06 | 1.43970920912e-05 | 0.000138935012234 | 0.000410940893696 |
| position deg/day (longitude_speed) | 1152 | 6.93016966369e-07 | 0.000116117852285 | 0.00465802087965 | 0.0126235168427 |

Boundary changes in 1152 ecliptic longitude rows:

| Sign | Nakshatra | Pada | D60 |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 |
