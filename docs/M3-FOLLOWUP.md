# M3 external validation and sidereal convention follow-up

Sidereal positions and chart angles now default to **mean-equinox longitude
minus ayanamsa**. The previous apparent convention remains explicit. Tropical
outputs, GAST/GMST, ARMC, standalone ayanamsa values and fitted anchors are
unchanged. Every position speed sample and batch call honors the selection.

```swift
let definition = try Ayanamsa(.lahiri, anchorMode: .referenceJ2000)
let standard = Zodiac.sidereal(definition) // .meanEquinox
let previous = Zodiac.sidereal(definition, convention: .apparent)
```

```python
definition = Ayanamsa("lahiri", anchor_mode="reference_j2000")
standard = Sidereal(definition)  # convention="mean_equinox"
previous = Sidereal(definition, convention="apparent")
```

Pass either zodiac to positions or angles. Zodiac JSON supports the same
`convention` strings; omitted means `mean_equinox`. A bare Python Ayanamsa
also selects the default. Compatibility anchors retain the provenance
**fitted to a reference implementation at J2000, not published**.

## Exact frame meaning

Sidereal position defaults override a true-of-date position equinox with the
mean-of-date matrix. Explicit mean-of-date and disabled precession/nutation
remain effective. The apparent mode preserves the requested frame/equinox,
including explicit mean-of-date. Equatorial output uses the same rule for its
matrix. An explicitly nutated ayanamsa still contributes its requested offset;
it is independent of this source-frame selection, and is false by default.

For sidereal angles, keep GAST, true obliquity and the physical horizon/meridian
intersections, remove longitude nutation dpsi, then subtract the ayanamsa.
This expresses the same points from the mean equinox. It does not replace
GAST with GMST or move the horizon intersection. ARMC remains GAST times 15;
cusps follow the final Ascendant. The existing orientation calculation provides
dpsi directly, without evaluating the full nutation series a second time.

Longitude normalization remains deliberate: **400° equals 40°**, and −320°
equals 40°, for both angles and sidereal time. All finite longitudes are
accepted; non-finite values still produce typed errors. Exact poles retain
their typed errors. The supplied `angles-error-longitude` row expects rejection
and therefore conflicts with this permitted convention. The unmodified raw
runner reports that one failure and exits 1; tests explicitly verify the exact
row identity and the 400°=40° behavior. No numerical mismatch is waived.

## Supplied files and measured results

The maintainer reports 1,652 external M3 checks and corrected future
sidereal-time keys: the reference's drift reaches 0.127 s, while Nirayana
agrees with ERFA to 1.3e-9 s. The three delivered files contain **1,400 rows**:
760 angle rows (756 numeric plus four error expectations), 384 position rows,
and 256 sidereal-time rows. Reference angle rows exclude instants after 2050.
Only the authorized numeric vectors directory was read. Copies match both
the source bytes and the subsequently supplied SHA-256 values:

- `m3-angles-reference.jsonl`: `66c231ed811fb96be98a43580000e0368a691a3d17715659a50bdedf9a979e08`
- `m3-sidereal-positions-reference.jsonl`: `cb0fe28ea5f0b70fdac402417fe2f647f1d09121a073c31eb13cde6018a110dd`
- `m3-sidereal-time-reference.jsonl`: `980fd7b07104846500d4771f0969ab68394def09fd09d0cfedd0b05b621f6fee`

All numerical rows pass in both Swift and Python using full DE440. CI runs
all time/angle rows and position dates covered by the small kernel; remaining
position dates run when `NIRAYANA_DE440` is configured. Reference rate
comparisons remain informational under the maintainer's earlier instruction:
26 of 384 exceed the old bound, max 6.76374e-5 degrees/day. Finite-difference
and language-parity checks still exercise the new convention's rates.

### Sidereal time against supplied ERFA keys



| Function | Unit | Count | Maximum error | 99th percentile | Failures |
| --- | --- | ---: | ---: | ---: | ---: |
| sidereal_time | s | 256 | 1.2789769243681803e-09 | 1.2789769243681803e-09 | 0 |

### Angles, with the documented longitude convention difference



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

### Sidereal position longitude by body

The mean-node maximum remains within its accepted 0.5 arcsec IERS-model
bound; other body-specific tolerances are unchanged. Latitude maximum over
all 384 rows is 0.00140466123 arcsec. All longitude/latitude rows pass.

| Body | Count | Maximum longitude error (arcsec) | P99 (arcsec) |
| --- | ---: | ---: | ---: |
| sun | 32 | 0.00112297223041 | 0.00112297223041 |
| moon | 32 | 0.00717093998901 | 0.00717093998901 |
| mercury | 32 | 0.00130543373871 | 0.00130543373871 |
| venus | 32 | 0.00217751704668 | 0.00217751704668 |
| mars | 32 | 0.0012692880091 | 0.0012692880091 |
| jupiter | 32 | 0.0016142912159 | 0.0016142912159 |
| saturn | 32 | 0.00101018590613 | 0.00101018590613 |
| uranus | 32 | 0.00143345206425 | 0.00143345206425 |
| neptune | 32 | 0.000929434577301 | 0.000929434577301 |
| pluto | 32 | 0.000995529853753 | 0.000995529853753 |
| mean_node | 32 | 0.314556265323 | 0.314556265323 |
| true_node | 32 | 0.0203443331429 | 0.0203443331429 |

## Regression and reproduction

203 Python tests and 37 Swift tests pass with full data. New regressions check
both conventions, all twelve bodies, scalar and batch/series calls, frame
switch precedence, central rates, longitude normalization, imported hashes,
and the unchanged GAST/ARMC behavior. The position language probe exercises
both sidereal conventions with exact agreement across 8,064 values, plus 460
ayanamsa values. The angle probe now covers both conventions for all five
fits, with and without optional ayanamsa nutation; results are in
[VALIDATION-M3-SIDEREAL-PARITY.md](VALIDATION-M3-SIDEREAL-PARITY.md).

```sh
python3 tools/validate_vectors.py --vectors tests/vectors/m3-sidereal-time-reference.jsonl --report docs/VALIDATION-M3-TIME-EXTERNAL.md
python3 tools/validate_vectors.py --vectors tests/vectors/m3-angles-reference.jsonl --validation-set reference_jpl --report docs/VALIDATION-M3-ANGLES-EXTERNAL.md
python3 tools/validate_vectors.py --vectors tests/vectors/m3-sidereal-positions-reference.jsonl --kernel /path/to/de440.bsp --validation-set reference_jpl --reference-rates-informational --report docs/VALIDATION-M3-SIDEREAL-EXTERNAL.md
python3 bench/m3.py --probe /path/to/NirayanaProbe --report docs/VALIDATION-M3-SIDEREAL-PARITY.md
```

The middle angle command intentionally exits 1 solely for the documented
normalization/rejection convention. Unknown functions, malformed rows and
unsupported convention values still fail. The M2 heliocentric closure remains
unchanged; M4 work has not started.
