# Release validation


The public source candidate omits 12 comparison files pending redistribution clearance. The numerical gate checks every file in the public manifest. Historical reports include the separate private suite and describe its broader coverage. The Python and Swift tests that require the private files are marked as skipped. The M2 and M4 parity scripts need the private files and are excluded from public CI.

From a checkout with `./python[test]` installed:

```sh
python tools/release_gate.py
```

The default selects pinned full DE440 and downloads it through the existing JPL
downloader, caching it under its SHA-256. An explicit local file still has its
size and hash verified. Missing files, failed downloads, wrong hashes, unknown
functions, non-finite results or any uncompleted release rows exit nonzero.
There is no fallback kernel. A separate source-policy check enforces the
clean-room and repository rules.

The existing `positions-horizons-full.jsonl` has 380 rows including June 1800
and June 2200. Those are older project-generated JPL keys, beyond the supplied
reference team's files. DE440s cannot run every existing row. Keeping every
existing key therefore requires full DE440 for the complete release gate;
CI selects that file explicitly and caches its verified SHA-256. An explicit
`--kernel-name de440s.bsp` run reports 190 rows requiring full DE440 and fails.
There is no automatic fallback. The complete local audit uses:

```sh
python tools/release_gate.py --kernel-name de440.bsp
# Already downloaded? The explicit file must match the same pin:
python tools/release_gate.py --kernel-name de440.bsp --kernel /path/to/de440.bsp
```

The public manifest contains 10 files and 2,807 rows. The historical [M6 run](M6-VALIDATION.md) includes the 12 comparison files withheld from this release. A pre-release run is mandatory before creating or
pushing a version tag. A failure is never converted to success by coverage
filtering. Future data outside the selected kernel must be reviewed and the
kernel selection explicitly changed, with another pinned authoritative file.

Pull-request CI instead runs the explicitly limited, offline logic tier:

```sh
python tools/release_gate.py --tier pr
```

This checks every manifest entry and function, evaluates all independent rows
and rows covered by the committed 4,360,192-byte subset, and reports the omitted
coverage. Its PASS label says **not a release gate**. Its count cannot be cited
as complete external validation. No network or large kernel is required.

The gate first evaluates 2,015 independent rows using a nonexistent kernel
path. This includes all ΔT, sidereal-time and angle files. A regression test
also replaces both kernel constructors with a failure and runs the three
supplied files for those functions (1,047 rows). This proves independence even
when a valid kernel happens to be available elsewhere on the machine.

## Pinned comparison profiles

`tests/vectors/manifest.json` records each file's SHA-256, nonblank row count,
validation set and profile. Every `.jsonl` file must be registered; every
registered file must exist. Original numerical data is never rewritten by the
gate. A changed or newly supplied file requires an explicit manifest review.
Repeated external IDs are retained; file hash and row count establish identity.

| Profile | Scope and acceptance |
| --- | --- |
| Standard / rates | Published truth bounds unchanged. Reference position rates are evaluated and displayed as informational, as requested by the maintainer; JPL rates stay enforced. |
| Analytic | M2 analytic parity is descriptive. Every row executes; its residuals and counts appear in informational rows, never accuracy-pass claims. |
| Heliocentric | Only heliocentric longitude/latitude in the supplied M2 pipeline file use a 0.7″ regression bound around the documented 0.641672″ convention divergence. This is an explicit release regression bound, not the 0.05″ primary accuracy claim. Other fields and JPL tolerances are unchanged. |
| Longitude | The single supplied 400° rejection expectation remains visibly informational. An additional enforced invariant verifies exactly the same result at 40°. All other angle statuses and fields are enforced. |
| Refraction | Only refracted supplied M4 events use 10 s / 60″ comparison bounds, as already documented in M4. All statuses/reasons and vacuum bounds remain strict. |
| ΔT diagnostic | The older supplied file's `model` string identifies its oracle, not a Nirayana model selector. For this pinned file only, evaluate the published default model and report every residual against the original 0.1 s diagnostic bound as informational. Unknown model selectors in ordinary vectors still fail. Historical/future differences were accepted explicitly without changing the published model. |

The one table groups by function, units and enforced/informational status,
showing measurement count, maximum absolute error, nearest-rank P99, number
beyond the selected bound, and enforced failures. A row can produce several
measurements; eclipse range rows contain multiple events. Row totals and
execution failures are printed separately, so measurement counts do not hide
incomplete evaluation. Informational values must still be finite, and malformed
inputs or unknown functions always fail, even in a descriptive profile.
