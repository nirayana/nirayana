# Reproduce the public sidereal longitude check

This supplemental, read-only audit checks Nirayana's published **sidereal
coordinate convention**, not a new determination of a historical ayanamsa.

## Independent data and explicit conventions

The existing public [JPL Horizons vector manifest](../tests/vectors/manifest.json)
pins the two position files by SHA-256. These files contain 665 rows derived
from recorded JPL Horizons responses (DE441). The audit selects 70 geocentric,
apparent planetary directions expressed in the **mean ecliptic/equinox of date**,
covering Sun, Moon and eight planet/barycenter targets at seven epochs in
1800, 1900, 1995, 2000, 2025, 2100 and 2200. The reference directions include
light time, aberration and solar deflection according to the recorded
conventions; "mean of date" removes the longitude nutation from the frame,
not the apparent-direction corrections. This is not a geometric position
comparison or a true/apparent-equinox sidereal test.

The Nirayana calculation uses the SHA-256-pinned **DE440** kernel, exactly
the recorded UT1 split and TT−UT1 value at every row, and the same
geocentric, mean-of-date ecliptic, apparent-direction conventions and planet
barycenter selection. Horizons uses DE441 rather than DE440; the measured
residual includes any differences between those solutions. The public
reference transformation and Nirayana both use ERFA for the astronomical
ecliptic frame, so the frame model itself is shared. The underlying Horizons
directions are external computations, not Nirayana-generated positions.

For each of the five explicitly disclosed J2000 TT anchor values
([source, exact constants and provenance](AYANAMSA-ANCHORS.md)), the script
independently evaluates the IAU 2006/P03 general precession polynomial
\(p_A\) as published in [Capitaine et al. (2005), A&A 432, table 4](https://www.aanda.org/articles/aa/pdf/2005/10/aa1908.pdf#page=10).
The expected mean sidereal longitude is computed by subtracting the disclosed
anchor plus the polynomial drift (arcseconds converted to degrees) from the
published mean ecliptic longitude, then normalizing into [0, 360). The
polynomial is evaluated directly rather than calling Nirayana's offset
function or ERFA's precession-coefficient accessor to construct expected
values. The script compares the computed offset and sidereal longitude
separately and uses circular angular error, including wrap cases.

These anchor constants are fitted compatibility values. Agreement in this
audit reproduces the disclosed convention; it does not establish that the
values were published historical definitions, independently determine the
numerical anchors, or test a different provider's implementation. See
[PROVENANCE.md](PROVENANCE.md) for their black-box origin and the 12 historical
comparison files omitted pending redistribution clearance. This audit does
not reconstruct those files or change their recorded hashes.

## Run it yourself

Clone this repository. With Python's existing test dependencies installed,
fetch the full pinned DE440 file using the existing downloader (the short
file does not cover both outer probe epochs):

```sh
python3 -m pip install './python[test]'
python3 tools/fetch_de440.py de440.bsp
# Pass the full path printed by the preceding command:
python3 tools/audit_sidereal.py --kernel /path/to/de440.bsp
```

The audit verifies the full kernel size and hash, and both vector file
hashes and row counts before comparison. It rejects missing/duplicate
body/epoch rows, non-finite values and non-normalized output. Every anchor
must agree with the polynomial-derived offset to 0.000001 arcsecond and
each longitude must satisfy the same public position bounds as
`tools/validate_vectors.py`: 0.05 arcseconds in 1900–2100, 0.5 arcseconds at
the two outer epochs. Exit status is nonzero if any check fails. It needs
no new runtime, package or CI dependency and makes no network requests once
the verified kernel is present.

## Observed run

Tested against the full 119,799,808-byte pinned DE440 kernel and the two
manifest-verified public position files:

| Anchor | Comparisons | Largest offset residual | Largest longitude residual |
| --- | ---: | ---: | ---: |
| Lahiri | 70 | 0″ at printed precision | 0.0227669944″ |
| Krishnamurti | 70 | 0″ at printed precision | 0.0227669944″ |
| Raman | 70 | 0″ at printed precision | 0.0227669944″ |
| Fagan-Bradley | 70 | 0″ at printed precision | 0.0227669944″ |
| Yukteshwar | 70 | 0″ at printed precision | 0.0227669944″ |

350 comparisons, 21 expected wrap cases, zero failures. There are 70
distinct underlying planetary reference rows, not 350 independently
observed positions. The same maximum longitude residual across the five
anchors is expected because all five use the same direction and precession
model with different disclosed constants. This does not broaden the
existing 665-row astronomy claim or replace the public release gate.
