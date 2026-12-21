# Vector validation

## Validation set: truth

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | arcsec (altitude) | 42 | 0.34730509225893158 | 0.34730509225893158 | 0 |
| rise | s | 54 | 0.029503001801201023 | 0.029503001801201023 | 0 |
| rise | status | 96 | 0 | 0 | 0 |
| set | arcsec (altitude) | 42 | 0.34660247805851085 | 0.34660247805851085 | 0 |
| set | s | 54 | 0.030448822266748721 | 0.030448822266748721 | 0 |
| set | status | 96 | 0 | 0 | 0 |

### Events moon, abs(latitude)<60: truth

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | s | 27 | 0.029503001801201023 | 0.029503001801201023 | 0 |
| rise | status | 27 | 0 | 0 | 0 |
| set | s | 27 | 0.030448822266748721 | 0.030448822266748721 | 0 |
| set | status | 27 | 0 | 0 | 0 |

### Events moon, abs(latitude)>=60: truth

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | arcsec (altitude) | 18 | 0.33871659242281638 | 0.33871659242281638 | 0 |
| rise | status | 18 | 0 | 0 | 0 |
| set | arcsec (altitude) | 18 | 0.30654127735054715 | 0.30654127735054715 | 0 |
| set | status | 18 | 0 | 0 | 0 |

### Events sun, abs(latitude)<60: truth

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | s | 27 | 0.029022460834582375 | 0.029022460834582375 | 0 |
| rise | status | 27 | 0 | 0 | 0 |
| set | s | 27 | 0.028909510305652475 | 0.028909510305652475 | 0 |
| set | status | 27 | 0 | 0 | 0 |

### Events sun, abs(latitude)>=60: truth

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| rise | arcsec (altitude) | 24 | 0.34730509225893158 | 0.34730509225893158 | 0 |
| rise | status | 24 | 0 | 0 | 0 |
| set | arcsec (altitude) | 24 | 0.34660247805851085 | 0.34660247805851085 | 0 |
| set | status | 24 | 0 | 0 | 0 |
