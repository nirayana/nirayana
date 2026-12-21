# Data-tool provenance

Recorded before implementation. All first-party Python files carry MIT SPDX
headers and are original implementations; no external implementation is copied.

| Files | Public source |
| --- | --- |
| `tools/fetch_de440.py` | JPL official planetary ephemeris download directory, standard-library HTTPS and SHA-256 |
| `tools/subset_spk.py` | NAIF DAF and SPK Required Reading, type 2/3 record layouts |
| `tools/extract_testpo.py` | JPL `testpo.440` header and original numeric records; JPL public user guide for object IDs, units and comparison tolerance |
| `tools/validate_vectors.py` | Original runner; numerical expected values only from recorded JPL lines |
| `python/tests/test_data_tools.py` | Original structural tests and lossless full/subset comparisons; JPL fixture |
| `tests/data/de440-test.bsp` | Lossless selection from official JPL DE440, Park et al. (2021), AJ 161:105 |
| `tests/vectors/spk-*.jsonl` | JPL `testpo.440`, URL, source hash and original line included in each record |

Authoritative URLs:

- https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/
- https://ssd.jpl.nasa.gov/ftp/eph/planets/ascii/de440/testpo.440
- https://ssd.jpl.nasa.gov/ftp/eph/planets/fortran/userguide.txt
- https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/daf.html
- https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/spk.html

Exact download sizes and SHA-256 hashes, derived-fixture hashes, coverage and
extraction counts are recorded in [DATA.md](DATA.md). First retrieval occurred
on 2026-09-21. The public user guide was consulted as documentation; no JPL
program source was read or adapted.
