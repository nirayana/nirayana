# SPK implementation provenance

Written before implementation. No third-party implementation was copied or adapted.

| First-party file | Public basis |
|---|---|
| `Sources/Nirayana/SPK.swift` | NAIF SPK Required Reading, types 2/3, descriptors and segment priority; NAIF DAF Required Reading, binary record layout. Differentiated Clenshaw recurrence derived directly from the stated polynomial recurrence. |
| `python/nirayana/spk.py` | Same specifications and algebra as the Swift implementation; identical floating-point evaluation order. |
| `Tests/NirayanaTests/SPKTests.swift` | Specification-derived structural synthetic records and polynomial identities. JPL testpo.440-derived vectors when present. |
| `python/tests/test_spk.py` | Same structural cases and external vector provenance as Swift. |

Sources consulted: <https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/spk.html> (revision 2021-08-31), <https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/daf.html>.
