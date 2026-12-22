# Calendar and time specification

These conventions and public sources were recorded before implementation.

Calendar conversion follows the civil day count and Julian-date equations in
Meeus, *Astronomical Algorithms*, second edition, chapter 7. Both Gregorian and
Julian calendars are proleptic; there is no regional reform gap. Years use
astronomical numbering: year zero is 1 BCE. Gregorian is the default. Dates must
have a valid day and a finite decimal hour in [0, 24). Weekdays are Monday=0
through Sunday=6. Invalid dates raise typed errors.

A scalar binary64 Julian date cannot retain every binary64 decimal hour: around
J2000 its spacing is about 40 microseconds. Exact calendar round trips therefore
use `JulianDate`, which stores an integer noon day number and the original
midnight-based decimal hour. Its scalar `value` accessor is explicitly rounded.
Calendar dates converted directly through this split representation retain all
four input fields exactly. The supported calendar range is astronomical years
-1,000,000 through +1,000,000.

Inputs are UT1. TT = UT1 + Delta T. No leap-second conversion is applied.
The Delta T interface accepts any immutable user model, including an explicit
constant override. The default combines the published historical cubic spline
of Stephenson, Morrison and Hohenkerk (2016), updated by the Addendum 2020
(published 2021), the USNO/IERS monthly observed TT-UT1 table, and an
extrapolation of the published 2016 parabola. The pinned tables, equations
and join conventions are specified below.

TDB-TT is evaluated using `eraDtdb` from the pinned ERFA release. Both languages
pass the same split TT date, the UT1 fraction since midnight, and geocentric
observer terms (east longitude=0 radians, distance from spin axis=0 km,
distance north of equatorial plane=0 km). The routine permits TT as a practical
approximation to its TDB date argument. Its documented approximation accuracy
and date limits apply. TT and TDB shifts are accumulated in the decimal-hour
component before normalization to preserve precision.

## Open conventions

- Gregorian or Julian calendar is explicit, with Gregorian the default.
- Delta T is pluggable; historical and future values are estimates, not measured
  facts. The default table snapshot and interpolation/join choice are versioned.
- Published ΔT tables are used as fitted (tidal acceleration −25.85
  arcsec/century²) with no adjustment for the ephemeris in use. DE440's own
  value is −25.936 arcsec/century². Loading a different ephemeris does not
  change the default ΔT model.
- The initial TDB-TT conversion is geocentric; observer-dependent terms require
  an explicit future API and are not silently included.
- Exact calendar round trips require the split JulianDate representation.

## Default Delta T model (recorded before model implementation)

The model is immutable and reproducible from the two pinned numeric tables in
`docs/data/`. Every call returns seconds; the evaluation path is explicit through
`regime` (`ancient_extrapolation`, `historical_spline`, `observed`, or
`future_extrapolation`). The default model supports the same years as the calendar. Its extrapolation
outside the measured era is a model assumption, with rapidly growing uncertainty.

1. For Y < -720, extrapolate the published 2016 equation (4.1),
   `-320 + 32.5*u*u`, `u=(Y-1825)/100`. The ancient join is explicit:
   `matchValueAndRate` / `match_value_and_rate` and `matchEndpoint` /
   `match_endpoint` apply the same constant offset matching the first spline
   value, while `publishedUnshifted` / `published_unshifted` evaluates the
   literal polynomial.
2. For -720 <= Y before the configured observation handoff, use all 58 cubic
   segments of the Addendum 2020 Table S15, superseding the 2016 table. For each
   segment [K0,K1), `t=(Y-K0)/(K1-K0)` and evaluate
   `((a3*t+a2)*t+a1)*t+a0` in that exact operation order. At a knot select the
   segment beginning there. Values are seconds. The spline itself is never
   extrapolated past its published range.
3. Observed monthly values are interpolated linearly in UT1 Julian days, from
   1973-02-01 through the pinned last observation, 2026-04-01. The first observed
   date is the default handoff; users may select a later handoff no later than
   the spline end 2019-01-01. The observation table is already TT-UT1: leap
   seconds are never applied by Nirayana. The monthly date labels are treated
   as UT1 midnight; their UTC-versus-UT1 subsecond distinction is negligible
   relative to monthly interpolation and is an explicit approximation.
4. After the final observation extrapolate toward the published 2016 equation
   (4.1), `P(Y) = -320 + 32.5*u*u`, `u=(Y-1825)/100`. This extends the fitted
   long-term parabola. It does not implement the tentative 1500-year LOD
   oscillation in that paper's equation (5.1). The addendum supplies updated
   historical spline coefficients; the long-term parabolic assumption remains
   explicit.

The decimal-year argument is the proleptic Gregorian year plus elapsed UT1 days
in that year divided by its calendar length. This continuous epoch convention is explicit.

The `extrapolationJoin` / `extrapolation_join` setting is explicit. Historical
spline and observed regimes are identical for all three values:

- `matchValueAndRate` / `match_value_and_rate` (default): before −720, applies
  the same constant endpoint offset as `match_endpoint`. After the final
  observation `(Y0, V0)`, with `(Y1, V1)` 12 monthly rows earlier so the annual
  cycle cancels, computes in this exact operation order:
  - `rate = (V0 - V1) / (Y0 - Y1)` (about −0.01 s/year)
  - `gap = V0 - P(Y0)` (about +257.5 s)
  - `gap_rate = rate - P'(Y0)`, `P'(Y) = (2 * 32.5) * (Y - 1825) / 10000`
    (about −1.32 s/year)
  - `fading = (gap_rate + gap/1000) / (1/1000 - 1/20)`, `x = Y - Y0`
  - `Delta T(Y) = P(Y) + ((gap - fading)*exp(-x/1000) + fading*exp(-x/20))`

  At `Y0` this matches the last observed value and the 12-month mean rate, not
  the slope of the last month, which includes the annual cycle. The unusual part
  of the recent rate fades over 20 years, and the remaining gap to the published
  parabola closes over 1000 years, whatever the sign of the observed rate. The
  two time constants are Nirayana choices, not published coefficients: round
  numbers chosen with the backtest below.
- `matchEndpoint` / `match_endpoint`: subtracts the parabola's value at the
  nearest endpoint and adds the endpoint value (first spline coefficient in
  antiquity, last observed value in the future). This constant offset avoids an
  artificial jump in value at the end of the table, but preserves the published
  parabolic rate `P'(Y)`, so the slope jumps at 2026-04-01 from about
  −0.01 s/year to +1.31 s/year. It is also a Nirayana convention, not a
  published coefficient.
- `publishedUnshifted` / `published_unshifted`: evaluates the literal published
  polynomial; at the 2026-04-01 observed endpoint its discontinuity is about
  257.5 seconds.

The historical/observed handoff retains the respective published values and can
have a small jump; it is not silently fitted. The unshifted parabola can have
large jumps, because it is a long-term fit rather than a local prediction.

Future Delta T predictions are intrinsically uncertain. The spline and monthly
data do not establish subsecond accuracy for every epoch. Since the Moon moves
about 0.55 arcseconds per second, Delta T uncertainty directly affects apparent
lunar longitude and cannot be removed by numerical precision alone.

The backtest below applies both future rules at past dates and compares them
with this repository's own later values (mean absolute error, in seconds, over
start dates every half year). Reproduce it with `python tools/backtest_delta_t.py`.

| First start | Years ahead | Start dates | `match_endpoint` (s) | `match_value_and_rate` (s) |
| ---: | ---: | ---: | ---: | ---: |
| 1721.0 | 1 | 609 | 0.50 | 0.06 |
| 1721.0 | 5 | 601 | 2.46 | 0.77 |
| 1721.0 | 10 | 591 | 4.69 | 2.10 |
| 1721.0 | 25 | 561 | 9.96 | 7.17 |
| 1721.0 | 50 | 511 | 15.11 | 11.38 |
| 1721.0 | 100 | 411 | 24.25 | 14.70 |
| 1851.0 | 1 | 349 | 0.57 | 0.09 |
| 1851.0 | 5 | 341 | 2.80 | 0.97 |
| 1851.0 | 10 | 331 | 5.38 | 2.45 |
| 1851.0 | 25 | 301 | 11.12 | 8.31 |
| 1851.0 | 50 | 251 | 13.15 | 12.34 |
| 1851.0 | 100 | 151 | 26.51 | 16.89 |
| 1974.5 | 1 | 102 | 0.68 | 0.07 |
| 1974.5 | 5 | 94 | 3.37 | 0.80 |
| 1974.5 | 10 | 84 | 6.75 | 2.16 |
| 1974.5 | 25 | 54 | 17.18 | 9.55 |

This ranks extrapolation rules; it is not an accuracy claim. Only the rows from
1974 use observed monthly values throughout. Earlier rows use the smoothed
spline, whose rate already reflects the following years, so they flatter the new
rule at short spans. The published parabola was itself fitted to this history,
and the two time constants were chosen with it. At 50 and 100 years, typical
errors remain above 10 seconds.

## Vector fields

The canonical schemas for calendar, delta T and time vectors are in
[VECTORS.md](VECTORS.md). Calendar anchor vectors are extracted from the saved
JPL Horizons responses in `tests/references/`; the exact queries and original
numeric lines accompany every vector. Calendar comparison is exact. Split
precision, model continuity and interpolation are also tested as structural
properties. Model input tables are not presented as independent accuracy keys.


## Tidal-acceleration convention

The maintainer's validation team resolved the residual in the historical
[source-edition audit](DELTA-T-AUDIT.md): the reference adjusts published ΔT
for its selected lunar tidal acceleration. At year 1000.0, selecting the
2016 fit's −25.85 arcsec/century² returns 1467.654 s exactly; the reference's
reported DE431 default, −25.80 arcsec/century², returns 1463.504 s.
This reference behavior is recorded from the team's numerical report; no
reference source code was consulted. The 2016-versus-2020 edition difference
remains separate from that adjustment.

The team reports the following magnitudes for the effect of the
published-table versus ephemeris-adjusted choice:

| Epoch | Reported ΔT effect (s) |
| --- | ---: |
| 1950 onward | 0 |
| 1900 | 0.098 |
| 1800 | 0.78 |
| 1000 | 29.5 |
| −720 | 232 |

These are supplied comparison measurements, not an implemented correction
formula or accuracy bounds. An optional adjustment is a future model option;
its equation, epoch convention and applicability must be specified from a
public source before implementation. It must require explicit selection and
must preserve the as-published default. No runtime adjustment is added here.

Regenerated external ΔT keys record the reference's tidal-acceleration
setting under `conventions`, in arcsec/century². This is reference-generation
metadata, separate from Nirayana's `delta_t_model` selector. The runner
already accepts additional convention metadata on ΔT rows without changing
the selected model. The regenerated files have not been supplied for a local
rerun; their reproducibility is reported by the validation team.
