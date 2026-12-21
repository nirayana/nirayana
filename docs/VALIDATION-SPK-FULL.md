# Vector validation

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| spk | au | 5608 | 7.1054273576010019e-15 | 2.2204460492503131e-16 | 0 |
| spk | au/day | 5746 | 2.0816681711721685e-17 | 6.9388939039072284e-18 | 0 |

3150 of 11354 components differ beyond half the final printed decimal.
JPL prints 20 decimals but its documented comparison tolerance is 1e-13 au or au/day.
The table applies that published tolerance; it does not claim agreement to every printed digit.
