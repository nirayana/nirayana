# Historical delta T: source-edition audit

Audited 2026-09-22. The runtime model and its extrapolation are unchanged.

## Finding

Nirayana matches **Table S15 of Addendum 2020** (published in 2021), including
1650.393 s at Gregorian decimal year 1000.0. The original **2016 Table S15**
gives 1467.654 s at exactly that year. Both are published fits, but they are
different coefficient editions; citing only the 2016 paper hides that choice.
This audit establishes correspondence to the tables, not which fit is closer
to the unknown physical rotation of the Earth at a particular ancient date.

The published table revision accounts for 182.739 s at year 1000.0.
The validation team has now resolved the remaining residual: the reference
rescales published ΔT for the selected lunar tidal acceleration. With
−25.85 arcsec/century², the acceleration assumed by the 2016 tables, it returns
**1467.654 s exactly**. Its reported DE431 default of −25.80 arcsec/century²
returns **1463.504 s**. The earlier 4.154 s residual used the rounded report
1463.5 s; the supplied unrounded pair differs by 4.150 s. This is an adjustment
convention, not a discrepancy in the original table.

These reference results and their explanation were supplied by the validation
team. No reference implementation code was accessed. The 2016-versus-2020
finding stands, and Nirayana continues to use the published tables as fitted,
without an ephemeris-dependent tidal-acceleration adjustment. DE440's value
is −25.936 arcsec/century²; see the [open convention and reported effects](TIME.md#tidal-acceleration-convention).

## Primary evidence and reproduction

- Stephenson, Morrison & Hohenkerk (2016),
  [paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC5247521/),
  [official numerical supplement v1](https://doi.org/10.6084/m9.figshare.4290866.v1),
  archive `rspa20160404_si_002.zip`, `Table-S15.txt`, row 3:
  `1000.0 1500.0 1467.654 -2452.187 2460.927 -1183.759`.
- Morrison, Stephenson, Hohenkerk & Zawilski,
  [Addendum 2020](https://doi.org/10.1098/rspa.2020.0776),
  [official numerical supplement v2](https://doi.org/10.6084/m9.figshare.13885863.v2),
  archive `rspa20200776_si_002.zip`, `Table-S15.2020.txt`, row 4:
  `1000.0 1150.0 1650.393 -753.210 184.811 -25.346`.

Both tables specify `delta T = a0 + a1*t + a2*t^2 + a3*t^3`, where
`t = (year - Ki)/(Ki+1 - Ki)`. At an interval's initial year, `t=0`, so the
value is directly its `a0`. At knots we select the later row, consistent with
the runtime convention. The preceding rounded row can differ by 0.001 s;
that printing effect cannot explain a multi-second residual.

The two tables are retained under `docs/data/`, with byte hashes and CC BY 4.0
attribution in [PROVENANCE-TIME.md](PROVENANCE-TIME.md). Run:

```sh
python3 tools/audit_delta_t.py
```

The audit parses the original printed decimal coefficients independently of
the generated runtime constants, evaluates each power using decimal
arithmetic, and compares the runtime at January 1 and at four samples per
year from -720 through 1749. Samples use Gregorian decimal years; this is an
audit of the historical spline, not a comparison of extrapolation conventions.
It does not generate scientific validation keys from another implementation.

| Year | 2016 S15 (s) | 2020 S15 (s) | Nirayana (s) |
| ---: | ---: | ---: | ---: |
| -720 | 20550.593000 | 20371.848000 | 20371.848000 |
| 0 | 10574.294815 | 10441.312576 | 10441.312576 |
| 500 | 5599.744162 | 5586.600523 | 5586.600523 |
| 1000 | 1467.654000 | 1650.393000 | 1650.393000 |
| 1150 | 921.519837 | 1056.647000 | 1056.647000 |
| 1500 | 292.635000 | 292.343000 | 292.343000 |
| 1600 | 89.380000 | 109.127000 | 109.127000 |
| 1650 | 43.736000 | 43.952000 | 43.952000 |
| 1700 | 14.583128 | 14.099507 | 14.099507 |
| 1750 | 16.196457 | 16.875857 | 16.875857 |
| 1850 | 9.317000 | 9.338000 | 9.338000 |

9880 historical samples; maximum absolute decimal residual: 4.503000216E-12 s

The source-edition revision is substantial before 1750 (for example, about
183 s at year 1000 and 20 s at 1600), but is not a uniform offset. The supplied
modern/future comparison summaries are recorded in PROVENANCE.md. Future
predictions depend on the chosen extrapolation and join; matching another
model's future numbers is not a reason to replace the documented published
parabola and endpoint convention.
