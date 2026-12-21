# Vector validation

## Validation set: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| angles | arcsec (armc) | 756 | 0.0015414321978823864 | 0.0015414321978823864 | 0 |
| angles | arcsec (ascendant) | 756 | 0.053779648715135409 | 0.0089844658305082703 | 0 |
| angles | arcsec (cusp) | 6048 | 0 | 0 | 0 |
| angles | arcsec (mc) | 756 | 0.0014259064073485206 | 0.0014259064073485206 | 0 |
| angles | status | 4 | 1 | 1 | 1 |

Failing vectors:

- `angles-error-longitude`: 1 status, tolerance 0

### Angles nonpolar: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| angles | arcsec (armc) | 252 | 0.0015414321978823864 | 0.0015414321978823864 | 0 |
| angles | arcsec (ascendant) | 252 | 0.0033302723522865563 | 0.0023520774448115844 | 0 |
| angles | arcsec (cusp) | 2016 | 0 | 0 | 0 |
| angles | arcsec (mc) | 252 | 0.0014259064073485206 | 0.0014259064073485206 | 0 |
| angles | status | 1 | 1 | 1 | 1 |

Failing vectors:

- `angles-error-longitude`: 1 status, tolerance 0

### Angles polar: reference_jpl

| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| angles | arcsec (armc) | 504 | 0.0015414321978823864 | 0.0015414321978823864 | 0 |
| angles | arcsec (ascendant) | 504 | 0.053779648715135409 | 0.015944990070693166 | 0 |
| angles | arcsec (cusp) | 4032 | 0 | 0 | 0 |
| angles | arcsec (mc) | 504 | 0.0014259064073485206 | 0.0014259064073485206 | 0 |
| angles | status | 3 | 0 | 0 | 0 |
