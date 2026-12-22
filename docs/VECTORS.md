# Shared vector contract

Each UTF-8 JSONL line is an object with a unique string `id`, a string `fn`,
objects `input`, `expect`, and `conventions`. Angles are degrees, distances au,
speeds degrees/day and au/day, geographic longitudes east-positive. Numeric
times are Julian days UT1 unless explicitly marked TT or TDB. A split time can be
provided as `{"day_number": integer, "hour": number}` for exact calendar tests.
Dates use astronomical year numbering. Each independently extracted key also
includes `source` with URL/query, retrieval identity and original numeric data.

M1 implements calendar, delta T, time conversion and `spk`; M2 adds `position`
and `ayanamsa`; M3 adds `sidereal_time` and `angles`; M4 adds rise/set; M5 adds both eclipse runners and enumeration.
Unknown functions fail in a full run, including parity sets. A milestone runner
may explicitly select supported functions and report all exclusions.

| fn | input | expect | conventions |
| --- | --- | --- | --- |
| calendar | `direction`: `to_jd` or `from_jd`; for to_jd: `year`, `month`, `day`, `hour`; for from_jd: `jd` (scalar or split) | `jd` for to_jd; `year`, `month`, `day`, `hour` for from_jd; optional `weekday` Monday=0 | `calendar`: `gregorian` or `julian`; `representation`: `split` or `scalar` |
| delta_t | `ut_jd` | `seconds` | `model`, exact table snapshot and join parameters; `absolute_tolerance_seconds` |
| time | `ut_jd`, optional constant `delta_t_seconds` | `tt_jd`, `tdb_jd`, `tdb_minus_tt_seconds` | `model`, `erfa_version`, `observer`: `geocenter`; split values recommended |
| spk | `tdb_seconds` from JD 2451545.0, NAIF `target`, `center` | `component` (1..6), `value` | `frame`: `J2000`, `units`: `au` or `au/day`, `tolerance`, `astronomical_unit_km`, `ephemeris`: `DE440` |
| position | `body`, `ut_jd`; optional `zodiac` object | `longitude`, `latitude`, `distance`, `longitude_speed`, `latitude_speed`, `distance_speed` | `origin`: `geocentric` or `heliocentric`; `frame`: `ecliptic` or `equatorial`; `equinox`: `true_of_date` or `mean_of_date`; `light_time`, `solar_deflection`, `aberration`, `precession_nutation` booleans; `planet_reference`: `center` or `barycenter`; `delta_t_model` |
| ayanamsa | `name`, `ut_jd`; optional `epoch_jd`, `epoch_degrees`, `anchor_mode` | `degrees` | definition citation, `include_nutation`, `delta_t_model` |
| sidereal_time | `ut_jd`, `kind`: `mean` or `apparent`; optional east `longitude` | `hours` | `delta_t_model`, `iau`: `2006/2000A` |
| angles | `ut_jd`, `latitude`, `longitude`, optional `zodiac` | `ascendant`, `mc`, `armc`; optional `whole_sign_cusps` length 12 | `delta_t_model`, `obliquity`: `true`, `sidereal_time`: `GAST` |
| rise / set | `body`, `after_ut_jd`, `latitude`, `longitude`, `elevation_m`, `window_days` | `status`: `event`, `always_above`, `always_below`, `no_event`; `ut_jd` for event; `reason` for no_event | `disc`: `upper_limb` or `center`; `refraction`: `none` or explicit named formula; `pressure_hpa`, `temperature_c`, `horizon_degrees`; lunar parallax enabled; `delta_t_model` |
| solar_eclipse | `after_ut_jd`; optional `window_days` or `end_ut_jd` | `greatest_tt_jd` (canon) or `greatest_ut_jd`, `kind`: `total`, `annular`, `hybrid`, `partial` | adopted solar/lunar/Earth radii and shape; `delta_t_model` |
| lunar_eclipse | `after_ut_jd`; optional `window_days` or `end_ut_jd` | `maximum_tt_jd` (canon) or `maximum_ut_jd`, `kind`: `total`, `partial`, `penumbral` | `shadow_rule`: `chauvenet` or `danjon`; all enlargement/radius parameters; `delta_t_model` |

The optional `zodiac` object is `{"kind":"tropical"}` or
`{"kind":"sidereal","ayanamsa":"name"}` with explicit epoch overrides when
needed. Equatorial position vectors use the longitude/latitude fields for right
ascension/declination in degrees, avoiding an implicit hours conversion.

Requested acceptance tolerances: position angles 0.05 arcsec in 1900–2100 and
0.5 arcsec outside; longitude speed 1e-5 deg/day; ayanamsa 0.1 arcsec; mean node
0.5 arcsec (maintainer-approved IERS-model bound); true node 1 arcsec; Ascendant/MC 0.5 arcsec; sidereal time 0.01 s;
rise/set 2 s below absolute latitude 60 degrees, otherwise 2 arcsec in event
altitude; eclipse type identical and event time within 60 s; calendar exact
through the split representation. Circular angles are compared by their
shortest signed separation. The table reports count, maximum error,
nearest-rank 99th percentile and failures, separating quantities with different
units. Full-range keys are skipped explicitly in CI without a full kernel.

## Time runners and model objects

`tools/validate_vectors.py` dispatches `calendar`, `delta_t`, `time`, `spk`
and the M2 `position`/`ayanamsa` and M3 `sidereal_time`/`angles` runners. Time and angle runs need no kernel. Each expected
time/position field is a separate measurement, with its field name appended
to the vector ID and reported separately. Unsupported functions, model kinds,
expected fields, non-finite numbers and negative/non-finite tolerances fail.

For `delta_t`, `time`, `position`, `ayanamsa`, `sidereal_time` and `angles`, `conventions.delta_t_model` is one of:

- `{"kind":"constant","seconds":69.0}`: construct `ConstantDeltaT(69.0)`.
- `{"kind":"default"}` or `"default"`: the pinned published default model.
  Optional object fields are `extrapolation_join` (`match_value_and_rate`,
  `match_endpoint`, or `published_unshifted`) and `observation_start` (scalar or
  split Julian day).

Omission uses the default model. The legacy `conventions.model` field accepts
these same forms for delta T and time. For time, `input.delta_t_seconds` is
also accepted as a constant override. Multiple model selectors are rejected
instead of silently choosing between them. Snapshot identities remain source
metadata; this runner never downloads or selects another table implicitly.
`conventions.model` is reserved, so an oracle name in that field is an error,
not harmless metadata. Put it in `source.reference` and put physical selections
in `conventions.delta_t_model`. A malformed selector fails with an actionable
message; it is never silently replaced with a default or omitted by the gate.

Delta T requires `absolute_tolerance_seconds`. Time uses that convention for
all requested fields (default zero); expected fields can be any nonempty
subset of `tt_jd`, `tdb_jd`, `tdb_minus_tt_seconds`, `delta_t_seconds`.
Split expected dates compare elapsed seconds without collapsing the day and
hour to a scalar. Scalar expected dates compare rounded scalar Julian days,
then express their difference in seconds; set a tolerance appropriate to the
source's printed precision. Time requires geocentric ERFA 2.0.1 conventions
when those fields are supplied; unsupported observers/versions fail.

The position adapter calls `ephemeris.position(body, instant, **options)`.
It forwards the input zodiac and all supplied position conventions listed in
the table as keyword options (except `delta_t_model`, used to build the
instant). The result must expose the six documented attributes. The model is
constructed anew per row, including zero or negative constant values.
`absolute_tolerances` optionally maps expected field names to tolerances in
that field's units. Default longitude/latitude and longitude-speed tolerances
are those above (node longitude uses its specific bound). Distance, latitude
speed and distance speed require explicit tolerances, since no bound for
those quantities has been agreed. Each requested field is checked; unknown
fields fail. Optional position conventions also include `speed_step_seconds`,
`light_time_tolerance_seconds`, `light_time_max_iterations`, and
`deflection_limiter`, with defaults defined in POSITIONS.md.


For external ΔT keys, record the reference's lunar tidal-acceleration setting
in `conventions`, including units of arcsec/century², alongside the table
edition and model options. This records how the reference values were
produced; it is not an option inside `delta_t_model` and does not enable an
adjustment in Nirayana. The ΔT runner accepts such additional convention
metadata. The default uses the published fit at −25.85 arcsec/century² without
rescaling for DE440's −25.936 value; see [TIME.md](TIME.md#tidal-acceleration-convention).
The validation team reports that its regenerated keys include this setting
and reproduce exactly; no local rerun is claimed until those keys are supplied.


## M2 ayanamsa fields and validation sets

Ayanamsa `epoch_jd` is explicitly TT (scalar or split); `epoch_degrees` is the
mean-equinox offset. Both fields are required in default `anchor_mode: explicit`.
Alternatively `anchor_mode: reference_j2000` in `input` selects the recorded
compatibility fit and forbids explicit epoch/value fields. Its provenance is
**fitted to a reference implementation at J2000, not published**. `tropical`
requires neither and returns zero. `include_nutation` defaults false; it adds
nutation at the evaluated epoch, not an epoch-to-epoch nutation difference.
`absolute_tolerance_arcsec` defaults to 0.1. The row's constant ΔT is used to
construct the Instant before evaluating precession/nutation.

Sidereal zodiac objects carry `epoch_jd`, `epoch_degrees`, `include_nutation`,
and `anchor_mode`
alongside `kind: sidereal` and `ayanamsa`. Since the M3 follow-up, zodiac
objects also accept `convention: mean_equinox` (default) or `apparent`. Their semantics match the ayanamsa
runner. Example (the numbers are synthetic, not a historical definition):

```json
{"kind":"sidereal","ayanamsa":"lahiri","epoch_jd":2451545.0,"epoch_degrees":23.0,"include_nutation":false}
```

Each row may specify top-level `validation_set`: `truth` (default),
`reference_jpl`, or `parity`. Reports group these separately. Truth and
JPL-grade reference use pass/fail tolerances. Parity deviations do not cause a
nonzero exit; they report P50/P90/P99/max, counts beyond descriptive bounds,
and counts of ecliptic-longitude changes across sign (30°), nakshatra (360/27°),
pada (360/108°), and D60 (0.5°) partitions. The supplied zodiac convention is
used unchanged; equatorial rows are excluded from zodiac-boundary counts.
Malformed rows, non-finite results and unknown functions still fail for parity.
Set identity never changes the ephemeris calculation or its options.

`python3 tools/validate_vectors.py --vectors file1.jsonl file2.jsonl --kernel
/path/to/kernel.bsp --report report.md` accepts mixed sets and at least 50,000
rows in one invocation. `bench/m2.py --scale` measures 50,000 evaluations plus
reporting without treating repeated load-test rows as new scientific evidence.

### External M2 rate comparisons

`--reference-rates-informational` retains all `reference_jpl` position rate
residuals in a separate informational table without making them acceptance
failures. This opt-in addresses the maintainer's reported reference-convention
residuals. It never changes `truth` rate checks, position-angle/distance checks,
malformed-input rejection or unknown-function rejection. Analytic parity remains
descriptive as before. The default invocation still enforces reference rates;
apply this flag when running the team's M2 reference keys. Explicit per-row
mean-node tolerances still override the new 0.5 arcsec default.

### Imported external M2 files

The four `m2-*-reference.jsonl` / `m2-positions-parity.jsonl` files are
byte-identical copies of maintainer-supplied keys; full hashes are in
[AYANAMSA-ANCHORS.md](AYANAMSA-ANCHORS.md). They have no `validation_set` field.
Use `--validation-set reference_jpl` or `--validation-set parity` to assign
set identity to untagged rows without editing the files. An explicit row
identity is preserved. Without this option, untagged rows still default to
`truth`. The option never infers identity from a file name or source text.

Reproduce the external reports with:

```sh
python3 tools/validate_vectors.py --vectors tests/vectors/m2-ayanamsa-reference.jsonl --validation-set reference_jpl --report docs/VALIDATION-AYANAMSA-REFERENCE.md
python3 tools/validate_vectors.py --vectors tests/vectors/m2-positions-reference.jsonl tests/vectors/m2-pipeline-reference.jsonl --kernel /path/to/de440.bsp --validation-set reference_jpl --reference-rates-informational --report docs/VALIDATION-M2-REFERENCE.md
python3 tools/validate_vectors.py --vectors tests/vectors/m2-positions-parity.jsonl --kernel /path/to/de440.bsp --validation-set parity --report docs/VALIDATION-M2-ANALYTIC.md
```

The second invocation currently exits 1 for the 14 known heliocentric angular
checks. Those failures remain visible; rate exceptions do not hide them.
Ayanamsa and analytic-parity invocations exit 0, with parity descriptive only.


## M3 sidereal time and chart angles

`sidereal_time` requires `input.kind` and returns one circular-hours comparison:
abs(wrap24(actual − expected + 12) − 12) × 3600 seconds. Optional
`absolute_tolerance_seconds` defaults to 0.01; `iau`, when present, must be
`2006/2000A`. Longitude defaults to Greenwich (0°), positive east.

`angles` requires latitude, longitude, UT1, and all three expected angles;
`whole_sign_cusps` is optional. Its zodiac object uses the same explicit or
`reference_j2000` anchor contract as positions. `absolute_tolerance_arcsec`
defaults to 0.5 for Ascendant, MC and ARMC. Cusps require exactly 12 finite
multiples of 30 in [0,360), in house order, with zero comparison tolerance.
Sidereal subtraction changes Ascendant/MC/cusps, never ARMC. Only true
obliquity, GAST and IAU 2006/2000A conventions are accepted; unknown
conventions fail. Each row's ΔT model is applied before frame evaluation.

An error vector may instead contain only `expect.error`, one of
`polar_location`, `undefined_ascendant`, or `invalid_input`. A successful
calculation or different error fails. Non-finite JSON fields remain malformed
vectors, not numerical keys. Reports show nonpolar (abs(latitude) < 66°) and
polar (>=66°) tables in addition to the combined table. This reporting boundary
is fixed; the singularity tests use date-dependent true obliquity.

Reproduce the M3 scientific reports:

```sh
python3 tools/horizons_m3.py
python3 tools/validate_vectors.py --vectors tests/vectors/m3-sidereal-horizons.jsonl tests/vectors/m3-angles-horizons.jsonl --report docs/VALIDATION-M3-HORIZONS.md
python3 tools/validate_vectors.py --vectors tests/vectors/m3-heliocentric-horizons.jsonl --kernel /path/to/de440.bsp --report docs/VALIDATION-HELIOCENTRIC-CLOSURE.md
```

The extractor verifies recorded response hashes and does not contact JPL unless
`--fetch` is supplied. Native Horizons local sidereal observations live under
`tests/references/` as diagnostics, outside the acceptance vector directory;
they include different frame/Earth-orientation conventions. See the
[M3 report](M3-REPORT.md) for the independent frame-aligned extraction and the
closure of the M2 heliocentric convention divergence. The original M2 reference
report and its 14 residuals remain unchanged as a record of that comparison.


The sidereal convention is in the **zodiac object**, not the top-level
position `equinox` option. The new default selects mean-of-date positions;
`apparent` preserves the configured position equinox. For angles it removes
dpsi before subtracting the ayanamsa, while preserving GAST, true obliquity
and ARMC. This explicit change affects old sidereal keys lacking `convention`;
use an in-memory `apparent` selection when reproducing the pre-follow-up
behavior and retain original supplied file bytes. No source metadata is
interpreted as a calculation option. Longitude normalization is unchanged:
400 degrees equals 40 degrees. The one imported error key requiring rejection
remains a visible convention mismatch, not a waived numerical tolerance.


## M4 four-status event contract

A `no_event` result has `reason: opposite_event_only` or `reason: tangency`.
Always-above/below requires no crossing of either direction and no tangency
anywhere in the window. An opposite crossing cannot be mislabeled circumpolar.
Tangency takes reason precedence when both geometries occur. Event windows
exclude their start and include their end; return the first requested crossing.
Input `elevation_m` and `window_days` are required. Additional conventions
include `horizon_dip` (boolean), `pressure_model` (`fixed` or
`standard_atmosphere`), and explicit physical-radius/search controls as
specified in RISE-SET.md. ΔT follows the existing model contract, forwarded
through every sample rather than replaced by the library default.


`refraction` is exactly `none`, `bennett`, or `constant`; `disc` is exactly
`upper_limb` or `center`. The flat convention object accepts all snake-case
EventOptions fields listed in RISE-SET.md, plus `delta_t_model`. Unknown fields
and unsupported values fail. The constant correction is
`constant_refraction_degrees`, default 34/60; the explicit pressure estimate is
`pressure_model: standard_atmosphere`. The fixed model with pressure 0 is vacuum.
Every event row must supply all six location/window/body inputs in the table.
Expected event time must lie in (after_ut_jd, after_ut_jd+window_days].
A status mismatch fails even if the high-latitude altitude residual passes.
Both `status` and `reason` comparisons are exact; `no_event` without a reason
fails. Reports provide separate tables for each body and |latitude|<60 / >=60.

Example shape (illustrative, not a numeric accuracy key):

```json
{"id":"moon-window","fn":"rise","input":{"body":"moon","after_ut_jd":2451545.0,"latitude":45,"longitude":0,"elevation_m":0,"window_days":1},"expect":{"status":"no_event","reason":"opposite_event_only"},"conventions":{"disc":"upper_limb","refraction":"bennett","pressure_hpa":1010,"temperature_c":10,"horizon_degrees":0,"horizon_dip":false,"pressure_model":"fixed","delta_t_model":{"kind":"constant","seconds":64}}}
```

The recorded JPL event file uses topocentric airless altitude/range from DE441,
then the documented limb/refraction target and five-point interpolation; a
three-point interpolation checks convergence. Local events select query
brackets only, never expected values. Source rows, requested UTC epochs,
DUT1/TT conversion and response hashes are retained. USNO minute-rounded
city records are a separate coarse diagnostic, not two-second vector keys.

### M4 event comparison tolerances

Event conventions also accept `absolute_tolerance_seconds` and
`absolute_tolerance_arcsec`. Each must be finite and nonnegative (booleans,
strings, negative values, NaN and infinity are rejected). Defaults are 2 s
and 2 arcsec. Seconds apply only below |latitude|=60°; arcseconds apply at and
above 60° to clearance evaluated at the expected event time. Both provided
values are validated regardless of latitude or expected status. They are
comparison controls only: they never enter EventOptions, move the event, or
relax the exact status/reason checks. Unknown convention fields still fail.

The supplied M4 event file has no tolerance overrides. Its original strict
report is retained in M4-REFERENCE-RAW.md. The explicit optional profile in
`tools/m4_reference.py --refraction-seconds 10 --refraction-arcsec 60` applies
these bounds in memory to refracted rows only. M4-REFERENCE-COMPARISON.md is
labeled with that profile; no expected values or supplied file bytes change.
The unrefracted and independent JPL keys retain the default scientific bounds.

## M5 eclipse runners

Both `solar_eclipse` and `lunar_eclipse` are implemented. Inputs use
`after_ut_jd` (scalar or split UT1); optional `window_days` defaults to 370
and accepts any finite positive window whose entire interval and required probes
fit the selected kernel (the 370-day cap was removed in 1.1). A next-event
expectation has `kind` and a time:
`greatest_tt_jd`/`greatest_ut_jd` for solar,
`maximum_tt_jd`/`maximum_ut_jd` for lunar, or generic `tt_jd`/`ut_jd`.
**Canon comparisons must supply TT**, never a UT conversion using NASA's ΔT.
A bounded empty search expects exactly `{"status":"no_event"}`.

For enumeration, supply `end_ut_jd` instead of `window_days`. Expect
`{"count":N,"events":[{"kind":"total","tt_jd":...},...]}`; `count` may
be omitted but, when present, must equal the array length. The runner checks
count first, then each ordered event's type and time. The interval is
(start,end]; empty intervals produce an empty list. No implicit date matching
or truncation makes a missing/extra event disappear. The separate full-canon
report also matches by date to make downstream diagnostics readable after a
count difference.

Conventions accept every `EclipseOptions` field in snake_case, the existing
`delta_t_model` object, and finite nonnegative `absolute_tolerance_seconds`
(default 60). `shadow_rule` is an alias for `shadow_enlargement`; supplying
both is an error. Unsupported inputs, expectations and conventions fail.
Types/counts always compare exactly. Output tables split solar/lunar and type
and label TT versus UT explicitly. Keep `source` and `validation_set` at the
row level: NASA rows are `truth`, external reference rows `reference_jpl`.
These are reported separately, never substituted for one another. Optional
gamma/magnitude were not added in M5.

## Complete release inventory

`tools/release_gate.py` verifies `tests/vectors/manifest.json`, runs all
registered JSONL files, rejects missing/unregistered files and unknown
functions, and prints one aggregate table. Comparison profiles preserve the
raw keys and explicitly distinguish convention diagnostics from enforced
accuracy bounds; see [RELEASE-GATE.md](RELEASE-GATE.md). A release pass requires
zero skipped rows. The offline PR tier is labelled as a limited logic check.
An absent kernel path positively tests every kernel-independent row before
any kernel-backed evaluation starts.
