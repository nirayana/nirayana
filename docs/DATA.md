# Ephemeris data and validation

The first download of each official JPL kernel establishes the size and SHA-256
pins in `tools/fetch_de440.py`. Every later download and cache reuse verifies
both pins. The cache defaults to the user's cache directory; large kernels and
app-sized subsets must remain outside the repository. Interrupted downloads
are discarded; a verified temporary file is atomically renamed into place.

`tools/subset_spk.py` implements the binary layout in NAIF's
[DAF specification](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/daf.html)
and record directories for [SPK types 2 and 3](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/spk.html).
Selection uses explicit NAIF target IDs and an inclusive TDB date range.
The writer copies complete coefficient records verbatim, adjusts the directory
epoch and count, and limits segment coverage to the requested range. The later
record is retained at internal boundaries. Segment priority and byte order are
preserved. Unsupported selected segment types and missing targets are errors.

Default targets are 1 through 10, 199, 299, 301 and 399: the planetary
barycentres, Sun, Mercury and Venus centres, Moon and Earth. DE440 does not
provide the other planet centres. The all-target 1800–2200 app subset and its
exact size are reported in the milestone validation report; it is not committed.
The sole committed kernel is `tests/data/de440-test.bsp`, approximately
1990–2030, with a strict 5,000,000-byte maximum.

`tools/extract_testpo.py` records each original JPL `testpo.440` line, source
URL, SHA-256 and line number alongside its answer. JPL object IDs 1–13 map to
NAIF IDs 1, 2, 399, 4, 5, 6, 7, 8, 9, 301, 10, 0, 3 respectively. Position
answers are in au; velocity answers are in au/day, using exactly
149597870.7 km/au and 86400 seconds/day. Nutation, libration and time-argument
records have no corresponding state in these kernels and are excluded with
counts reported by the extractor.

Shared `spk` vectors have `input` fields `tdb_seconds` (from JD 2451545.0),
`target` and `center`, and `expect` fields `component` (one-based, xyz position
then xyz velocity) and `value`.
`conventions` records J2000 axes, units, tolerance and ephemeris; `source`
records the source URL, file hash, original line and line number. The printed
decimal precision of each answer is retained as `printed_rounding`. JPL's
[public ephemeris user guide](https://ssd.jpl.nasa.gov/ftp/eph/planets/fortran/userguide.txt)
specifies 1e-13 au or au/day for comparisons, even though the records print
20 decimal places. `conventions.tolerance` uses that documented threshold;
the report separately counts discrepancies beyond half the printed last digit.

`tools/validate_vectors.py` writes a per-function table containing count,
maximum absolute error, nearest-rank 99th percentile and failures. Full-range
vectors and tests use externally cached kernels when explicitly supplied;
CI uses only the committed subset and its covered vectors.

## Recorded first retrieval and outputs

All files were retrieved directly over HTTPS from JPL on 2026-09-21.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| de440.bsp | 119799808 | `a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5` |
| de440s.bsp | 32726016 | `c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2` |
| testpo.440 | 858238 | `45084a7f406b8e41032e7d99dd8042d4df97a9f752a68c06d1a27af16693429f` |
| de440-test.bsp | 4360192 | `cbc88f8bd02763f39e776b8c51e961d2a70f4a597375adf8a67d7c300fb38c5d` |
| de440-1800-2200.bsp | 43544576 | `5f8227e8e97cedb9135f509f7babe68f8aa7caf1c971fd751e608071e17e5745` |

Both subsets contain all 14 default targets. The committed subset covers TDB
JD 2447892.5–2462502.5 (1990-01-01 through 2030-01-01). The external app subset
covers TDB JD 2378496.5–2524593.5 (1800-01-01 through 2200-01-01), and is
43.544576 MB (41.52734375 MiB). Full `testpo.440` contains 13,201 records:
11,354 supported state components and 1,847 excluded orientation/time records.
The fixture covers 412 of the supported records.

Reproduce the fixture and app subset from a fetched full DE440:

```sh
python tools/subset_spk.py "$DE440" tests/data/de440-test.bsp --start-jd 2447892.5 --end-jd 2462502.5 --max-bytes 5000000
python tools/subset_spk.py "$DE440" "$CACHE/de440-1800-2200.bsp" --start-jd 2378496.5 --end-jd 2524593.5
python tools/extract_testpo.py "$TESTPO" tests/vectors/spk-testpo.jsonl --start-jd 2447892.5 --end-jd 2462502.5
python tools/extract_testpo.py "$TESTPO" "$CACHE/spk-full.jsonl"
python tools/validate_vectors.py --kernel "$DE440" --vectors "$CACHE/spk-full.jsonl" --report docs/VALIDATION-SPK-FULL.md
```

`NIRAYANA_DE440` enables full/subset bit comparisons in Python tests.
Set both `NIRAYANA_DE440` and `NIRAYANA_FULL_VECTORS` to enable the full-range
JPL checks in both language test suites. A missing setting skips the optional
full-range check; an explicitly configured missing or invalid file fails.

## Losslessness check

The full kernel and the committed fixture agree in all six binary64 component
bit patterns for 45,247 evaluated states. The full kernel and the external
1800–2200 subset agree for 439,737 states. These checks include every retained
record boundary, its immediately adjacent representable times, both coverage
endpoints and 100 deterministic random epochs per segment. Separate tests
compare the raw retained coefficient bytes. Type 2 and type 3 structural tests
cover both byte orders and more than one DAF summary block.

Directory-epoch subtraction can round an epoch onto the wrong side of a record
boundary after subsetting shifts that epoch. Both the reader and writer correct
the estimated record index against the unchanged record midpoint and radius;
otherwise the coefficients alone would not guarantee bit-identical results.
