# Vector validation

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| spk | au | 210 | 4.4408920985006262e-16 | 5.5673781557130653e-17 | 0 |
| spk | au/day | 202 | 6.9388939039072284e-18 | 6.9388939039072284e-18 | 0 |

98 of 412 components differ beyond half the final printed decimal.
JPL prints 20 decimals but its documented comparison tolerance is 1e-13 au or au/day.
The table applies that published tolerance; it does not claim agreement to every printed digit.
