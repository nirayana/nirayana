# Accuracy, speed and sources

The full record behind the summary in the [README](../README.md).

**Public evidence:** the [release gate](RELEASE-GATE.md) runs the complete public [manifest](../tests/vectors/manifest.json), 10 files / 2,807 rows. It includes 665 JPL Horizons position rows, 324 JPL Horizons/ERFA chart-angle rows, 192 rise/set rows and 604 NASA eclipse-canon enumeration rows (containing 683 solar and 698 lunar events). The 256 supplied sidereal-time rows are also public.

**Historical evidence:** the broader suite used 22 files / 7,786 rows; 12 files / 4,979 rows are withheld pending redistribution clearance. The table below includes both public results and earlier comparison reports, not only checks reproducible from the public checkout. The [provenance inventory](PROVENANCE.md#public-validation-versus-withheld-comparison-files) identifies each withheld file. Historical validation-team and code-similarity reports are maintainer-supplied reports, not independently verified human audits.

## Accuracy and validation

| Milestone / quantity | Reference / source | Validated inputs | Reported worst error / result |
| --- | --- | ---: | --- |
| M1 SPK states | JPL testpo.440 | 11,354 supported components over full coverage; 412 committed CI components | 7.11×10⁻¹⁵ au position; 2.08×10⁻¹⁷ au/day velocity; published 10⁻¹³ bound met |
| M1 calendar | JPL Horizons and independent reference implementation | 12 + 78 rows, both calendar directions including weekday | Exact |
| M1 ΔT | Published 2016 / Addendum 2020 tables and observed USNO/IERS data; independent reference diagnostic | Published-knot audit and 31 supplied diagnostic rows | No universal cross-model bound; historical edition, tidal setting and future extrapolation differ; [audit](DELTA-T-AUDIT.md) |
| M2 planet/Moon apparent coordinates | JPL Horizons (DE441, recorded frame conversion with ERFA) | 665 rows, including 1800–2200 probes | Longitude 0.022767″; latitude 0.010554″; longitude rate 6.60×10⁻⁷ °/day |
| M2 ayanamsa compatibility | Independent reference implementation | 230 rows, five fitted J2000 anchors | 0.001005″; fitted, not published |
| M2 reference positions/pipeline | Independent reference implementation | 1,152 position + 420 pipeline rows; separate 1,152 analytic parity rows are descriptive | Planet/Moon coordinates and distances pass; mean node up to 0.31″ and heliocentric up to 0.641672″ are declared conventions; reference rates informational |
| M3 sidereal time | ERFA IAU 2006/2000A | 256 supplied rows, plus 324 recorded orientation rows | 1.3×10⁻⁹ s against ERFA |
| M3 angles and sidereal bodies | JPL Horizons/ERFA and supplied Swiss Ephemeris comparisons | 324 public angle rows; 760 withheld angle + 384 withheld body rows | Ascendant 0.053780″ maximum in historical combined gate; exact cusps and supported polar statuses; one 400° rejection expectation replaced by an explicit normalization check |
| M4 rise/set | JPL Horizons | 192 timed rows | 0.030448 s below 60°; 0.347305″ altitude residual at higher latitude |
| M4 event conventions | Independent reference implementation | 348 status rows, including 172 timed events | All statuses; 7.613603 s with refraction, 0.131001 s without; declared refraction-model difference |
| M5 eclipses | NASA Five Millennium Canons | 683 solar + 698 lunar events; 604 enumeration rows | Exact counts/types; greatest/maximum TT error 0.610 s solar, 15.370 s lunar |
| M5 eclipses | Independent reference implementation | 186 solar + 189 lunar comparisons in 328 rows, including four shared enumeration windows | Exact counts/types; TT error 8.685927 s solar, 4.668442 s lunar |

Counts distinguish vector rows, contained events and measured fields; they
are not additive independent epochs. The [release gate](RELEASE-GATE.md)
executes all **10 files / 2,807 rows**, displaying enforced and informational
comparisons separately. Benchmarks, mathematical invariants and Swift/Python
parity support correctness but are not independent accuracy authorities.

## What accuracy claims mean

With matched conventions and its best JPL-derived data configuration, an
independent mature reference agrees with Nirayana within the reported
comparison tolerances. DE440 is newer than that configuration's DE431-derived
data; planetary differences are generally milliarcseconds. That does not
establish universal superiority over another implementation.

The maintainer measured materially larger differences against that reference's
data-file-free fallback: 0.16″ on the Moon, 0.57″ on Mars and up to 45″ on the
true node. These are attributed comparisons, not measurements we reproduced
by loading excluded software. On sidereal time after about 2030, ERFA verifies
Nirayana's IAU result while the independent reference drifts by up to 0.127 s.
Nirayana is narrower in scope: **no asteroids, no fixed stars, and one house
system (whole sign)**. Sources, model choices and the validation tables define
the claim; they do not imply every application-level result is identical.

## Speed

The complete default apparent pipeline measures about **17,300 positions/s**
for a single-body series and **72,800/s** for many bodies at an instant on
single-threaded arm64 Swift. The 100,000/s target is **closed as measured, not met**: the first real sidereal
many-body integration measured 39.3 ms against 43.9 ms for the library being
replaced. M7 leaves positions unchanged. See [the adoption guide](ADOPTION.md). The 1.0 365-day paired sunrise/sunset baseline at 45° was **0.65 s**; M7
**1.1.0: 40.94 ms** for that paired ordinary-latitude batch. Measurements
and scope are in [the M7 report](M7-REPORT.md). These include the full
models, not reduced-accuracy substitutes. [The 1.1.1 report](LATITUDE-REPORT.md)
adds city comparisons and the 55–70° latitude series, with per-day careful search.

## Validation and development

All three languages run the same JPL testpo.440 vector keys. Recorded JPL Horizons
queries provide 665 apparent position rows in five frame configurations,
plus geometric spot checks, with the DE441 versus DE440 difference disclosed. Reports contain counts, maximum and 99th-percentile
errors and failures. See [the M2 report](M2-REPORT.md) and [M1 report](M1-REPORT.md),
[specification](SPEC.md), [vector contract](VECTORS.md) and
[provenance](PROVENANCE.md).

NASA eclipse-canon enumeration covers every event in DE440s: 683 solar and
698 lunar eclipses, with exact counts/types and maximum TT errors of 0.61 s
and 15.37 s respectively. See [the full table](M5-CANON.md). The historical maintainer-supplied comparison report records 78 exact calendar matches against external keys,
including weekdays, and 2,954 M2 external keys with the model-specific
residuals detailed in the M2 report; see provenance for the reported similarity scan. The
four M2 files were imported with verified hashes and rerun locally before public release; they are among the withheld files.
All 230 ayanamsa keys pass, with maximum error 0.00100495 arcsec; the documented
heliocentric residuals remain visible in the M2 report and are now classified
as convention-divergent after independent Horizons checks (max 0.000003″).
An independent reference implementation was used only as an external black-box
test oracle. Nirayana has no affiliation with its authors or providers.

```sh
python3 -m pip install './python[test]'
python3 -m pytest python/tests
swift test --scratch-path /tmp/nirayana-build
python3 tools/check_clean.py
```


The public source candidate omits 12 comparison files pending redistribution clearance. The numerical gate checks every file in the public manifest. Historical reports include the separate private suite and describe its broader coverage. The Python and Swift tests that require the private files are marked as skipped. The M2 and M4 parity scripts need the private files and are excluded from public CI.

PR CI uses only the committed test subset; release validation verifies the selected
large-kernel hash and cannot pass with omitted rows. To run full-range tests, fetch DE440,
obtain JPL testpo.440 from its recorded source and extract full-range vectors:

```sh
python3 tools/extract_testpo.py --help
```

Set `NIRAYANA_DE440` to the full kernel and `NIRAYANA_FULL_VECTORS` to the
extracted JSONL file, then run both suites. Keep build outputs, environments
and large datasets outside the source tree. [Contributing](../CONTRIBUTING.md)
describes the source restrictions, sign-off requirement and milestone gates.

## Release checks and contribution

From a source checkout with Python test dependencies installed:

```sh
python tools/release_gate.py --kernel-name de440.bsp
python tools/check_clean.py
```

This runs all pinned external files, including older JPL keys beyond DE440s.
For an offline PR logic check use `--tier pr`; it explicitly does not certify
a complete release. See [the gate contract](RELEASE-GATE.md),
[CONTRIBUTING](../CONTRIBUTING.md), [CHANGELOG](../CHANGELOG.md) and
[per-file provenance](PROVENANCE.md). No reference source is needed or
permitted for development or validation.

## Public sources and licences

The implementation is built from NAIF's SPK and DAF specifications; Park,
Folkner, Williams and Boggs (2021), DE440/DE441, AJ 161:105;
IAU SOFA/ERFA documentation; Meeus's *Astronomical Algorithms*; and the
Stephenson–Morrison–Hohenkerk 2016 paper and Addendum 2020 with primary
USNO/IERS observations. M2 also uses the *Explanatory Supplement to the Astronomical Almanac*
(3rd edition), IERS fundamental arguments and IAU 2006/2000A. The Indian
Calendar Reform Committee report (1955) remains the required Lahiri anchor
source; its numerical definition is unresolved. NASA eclipse canons provide M5
count, type and TT validation. JPL Horizons and testpo provide independent
numerical references. Exact links and per-file sources are in provenance.

Nirayana code is MIT; vendored ERFA and its TypeScript translation are BSD-3-Clause. Historical numerical tables
retain their CC-BY-4.0 attribution. See [LICENSE](../LICENSE), [NOTICE](../NOTICE)
and [time-data attribution](NOTICE-TIME.md). JPL ephemeris data is downloaded
at use time, apart from the small test subset.
