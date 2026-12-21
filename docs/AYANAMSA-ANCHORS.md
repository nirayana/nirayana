# Ayanamsa compatibility anchors

Provenance: **fitted to a reference implementation at J2000, not published**.

The maintainer supplied these numerical values from Swiss Ephemeris 2.10.03
reading JPL-derived data files as an external black box. No implementation,
port, wrapper or source was consulted. All anchors refer to JD 2451545.0 TT
(J2000), mean of date, no nutation.

| Name | Exact supplied binary64 decimal representation |
| --- | ---: |
| lahiri | 23.8570923254552 |
| krishnamurti | 23.760240012072813 |
| raman | 22.41079101207282 |
| fagan_bradley | 24.740299966181283 |
| yukteshwar | 22.47880299955449 |

Both languages adopt these decimal literals directly, without converting the
sexagesimal sanity-check figures. The values round-trip as binary64 and match
the constants embedded in the supplied keys. Inspection confirms exactly one
distinct `(epoch_jd, epoch_degrees)` pair per name across all 230 ayanamsa rows.

The validation team reports a maximum 0.001 arcsec difference and zero failures
over 230 keys from 1850–2145 using its full fitted values. It identifies the
file as `m2-ayanamsa-reference.jsonl`. The four files below were read only from
the maintainer-authorized vectors directory, copied byte-for-byte into
`tests/vectors/`, and verified against the supplied complete SHA-256 digests.
No other part of the external repository was read.

| File | Rows | SHA-256 |
| --- | ---: | --- |
| m2-ayanamsa-reference.jsonl | 230 | ef0c950a0112258af088d1c93a4aa6d7d2b3e431fa76fb1950f12fcd95546e62 |
| m2-positions-reference.jsonl | 1152 | 2b61863dabc462a4169a0b5c2886bd827d921a8722ea16c8960b51c39be6dbd0 |
| m2-positions-parity.jsonl | 1152 | c298461351de75921ed663cf7a4782612d9417e943c423a9f1e106aa0a24a635 |
| m2-pipeline-reference.jsonl | 420 | 75382d3c984cd985bcb065057e505a88a498bac3c3960ff1c323ba6066933947 |

These fits carry the reference's definitional choices, including precession
handling. They are a compatibility fit, not an independent derivation of
Lahiri from the 1956 Calendar Reform Committee definition (1955 report).
Any future directly sourced published definition is the primary path;
`reference_j2000` remains an explicitly selected compatibility mode. Bare
historical names still require caller-supplied anchors. Nutation is optional
and off by default for every name; tropical remains exactly zero.

Implementation inventory: `Sources/Nirayana/Ayanamsa.swift` and
`python/nirayana/ayanamsa.py` contain only the maintainer-supplied numbers and
the existing IAU 2006 propagation via pinned ERFA. API adapters and vector
runners forward the explicit mode. Tests check exact anchor adoption, selection,
nutation, sidereal propagation and all 230 supplied reference rows in both
languages. The reference is used for compatibility validation, not as a source
for the independently implemented precession algorithm.
