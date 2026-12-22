# Calendar and time provenance

Recorded before implementation. All original implementation is MIT; no external
calendar or time-model source code is copied.

| Files | Sources |
| --- | --- |
| `Sources/Nirayana/Calendar.swift`, `python/nirayana/calendar.py` | Meeus, *Astronomical Algorithms*, second edition, chapter 7, calendar day-count equations; integer leap-cycle arithmetic written for this project. |
| `Sources/Nirayana/Time.swift`, `python/nirayana/time.py` | ERFA `eraDtdb` documentation from pinned 2.0.1; IERS Conventions (2010), time-scale conventions; historical and observed numerical data listed below. |
| `Tests/NirayanaTests/CalendarTests.swift`, `python/tests/test_calendar.py` | Structural properties, exact round trips, invalid-input behavior; independent calendar vectors, when present, are maintainer/JPL-sourced. |
| `Tests/NirayanaTests/TimeTests.swift`, `python/tests/test_time.py` | Structural model properties and explicit override behavior; numerical reference keys only from approved independent vectors. |

Primary publications/data:

- Stephenson, Morrison & Hohenkerk (2016), *Measurement of the Earth's rotation:
  720 BC to AD 2015*, Proceedings of the Royal Society A 472:20160404,
  DOI [10.1098/rspa.2016.0404](https://doi.org/10.1098/rspa.2016.0404).
  [Author publication at PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5247521/).
- Morrison, Stephenson, Hohenkerk & Zawilski, *Addendum 2020 to Measurement of
  the Earth's rotation: 720 BC to AD 2015*, Proceedings of the Royal Society A
  477:20200776 (2021), DOI
  [10.1098/rspa.2020.0776](https://doi.org/10.1098/rspa.2020.0776).
- USNO, IERS Rapid Service/Prediction Center, monthly observed Delta T,
  [data](https://maia.usno.navy.mil/ser7/deltat.data),
  [product documentation](https://maia.usno.navy.mil/products/deltaT).
  Public-release data; the supplied column is already TT-UT1.
- [IERS Conventions 2010](https://iers-conventions.obspm.fr/content/tn36.pdf).
- ERFA 2.0.1, commit `9915ba38c9365f8b0738269b8c2ac1fdd5f8dee3`;
  vendored BSD-3 implementation is attributed in the main provenance document.

## Pinned numerical data

The 2020 table replaces the 2016 coefficients in full. Retrieved 2026-09-21
from the publisher archive [dataset v2](https://doi.org/10.6084/m9.figshare.13885863.v2),
file `26513569`, archive `rspa20200776_si_002.zip`, internal
`Table-S15.2020.txt`. The 58 rows and published decimal coefficients are
unchanged. Data copyright Morrison, Stephenson, Hohenkerk and Zawilski,
licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The table heading says -720 through 2019; its footnote volume number is
preserved verbatim, while the publication citation above uses volume 477.

- `docs/data/deltat-spline-2020.txt` SHA-256: `cfcb7dfcac62484f7175b3ca3831ca0345a79b806e8a3ef218093ffd19e5e723`.
- `docs/data/deltat-observed.txt` SHA-256: `9f88e53593495a09219fe956eeadea0fa9f8e3e02c310b2aa2b70852383cdf6f`.

Observed data snapshot retrieved 2026-09-21: 639 monthly records,
1973-02-01 through 2026-04-01. No runtime network access or updates.
These are model coefficients/input observations, not validation reference keys.

`tools/generate_time_data.py` translates these two primary-source tables into
immutable numeric literals in `Sources/Nirayana/DeltaTData.swift` and
`python/nirayana/_deltat_data.py`. No source implementation is adapted.

Future and ancient extrapolation: the 2016 publication's equation (4.1),
`-320 + 32.5*((year-1825)/100)^2`. This is an explicitly chosen extension of
its published long-term parabolic fit. The joins are Nirayana conventions, not
published coefficients: the constant endpoint offset (`match_endpoint`, and
`match_value_and_rate` before −720), and the default future return to the
parabola with its 20- and 1000-year time constants. The latter was derived here
from value and rate continuity, and its constants were chosen with
`tools/backtest_delta_t.py` from the two tables above.

## Original 2016 table retained for the source-edition audit

`docs/data/deltat-spline-2016.txt` is the unchanged `Table-S15.txt` from
`rspa20160404_si_002.zip`, official publisher
[dataset v1](https://doi.org/10.6084/m9.figshare.4290866.v1).
Copyright Stephenson, Morrison and Hohenkerk, CC BY 4.0. Retrieved for this
audit on 2026-09-22; SHA-256:
`b972e922e6a2b666c7fb4baa4014b84818066458a3c3d300d630d991621cd037`.
This is comparison evidence only, not a replacement runtime model or a new
scientific test-key set.
