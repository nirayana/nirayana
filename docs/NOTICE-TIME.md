# Numerical time data attribution

Historical Delta T spline coefficients: L. V. Morrison, F. R. Stephenson,
C. Y. Hohenkerk and M. Zawilski, *Addendum 2020 to Measurement of the Earth's
rotation: 720 BC to AD 2015*, Proceedings of the Royal Society A 477:20200776
(2021), [DOI](https://doi.org/10.1098/rspa.2020.0776).

Original numerical dataset [version 2](https://doi.org/10.6084/m9.figshare.13885863.v2),
Table-S15.2020.txt, is licensed under
[Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
The original table is preserved in `docs/data/deltat-spline-2020.txt`.
Generated program literals omit table prose and row indices without changing
any epoch bounds or polynomial coefficients.

The original 2016 coefficient table retained for comparison in
`docs/data/deltat-spline-2016.txt` is copyright F. R. Stephenson, L. V. Morrison
and C. Y. Hohenkerk, *Measurement of the Earth's rotation: 720 BC to AD 2015*,
[DOI](https://doi.org/10.1098/rspa.2016.0404). The unchanged numerical
[supplement v1](https://doi.org/10.6084/m9.figshare.4290866.v1), Table-S15.txt,
is also licensed under CC BY 4.0. It is audit evidence, not the runtime table.

Modern monthly Delta T values are supplied by the U.S. Naval Observatory's
IERS Rapid Service/Prediction Center. The
[product page](https://maia.usno.navy.mil/products/deltaT) states distribution
is approved for public release, unlimited. The pinned 2026-09-21 snapshot is
preserved in `docs/data/deltat-observed.txt`.

All original calendar, interpolation and time-conversion implementation is MIT.
