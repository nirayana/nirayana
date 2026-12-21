# SPK foundation

The reader follows [NAIF SPK Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/spk.html), sections on descriptors, precedence and types 2/3, and [DAF Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/daf.html), sections on file, summary and name records. Only IEEE little- or big-endian `DAF/SPK` files with ND=2, NI=6 are accepted. Metadata, linked records, array addresses and directory dimensions are checked before use. Files are copied into immutable storage; evaluations have no shared mutable cache.

`SPK.state(target, center, tdb_seconds)` in Python and `SPK.state(target:center:tdbSeconds:)` in Swift return `StateVector.position` in km and `StateVector.velocity` in km/s. Time is TDB seconds from JD 2451545.0. All segments must use frame 1 (J2000); other frames and data types raise typed errors. Opening errors, invalid time, unavailable coverage and disconnected body chains are explicit errors.

For a type 2 record, normalize time as x=(t−MID)/RADIUS. For each coordinate's coefficients c[0…n], start b1=b2=d1=d2=0, then visit k=n,…,1:

    b0 = ((2*x)*b1 - b2) + c[k]
    d0 = (2*b1 + (2*x)*d1) - d2
    b2 = b1; b1 = b0; d2 = d1; d1 = d0
    value = (x*b1 - b2) + c[0]
    derivative = (b1 + x*d1) - d2

The final derivative is divided by RADIUS. Both implementations preserve this operation order. Type 3 evaluates its six stored coordinate series with the same recurrence; its stored velocity polynomials define velocity. The constant coefficient uses its full weight. Interval selection estimates floor((t−INIT)/INTLEN), then corrects the index using the selected record’s MID±RADIUS bounds to prevent cancellation near interval edges. This preserves full-file/subset bit identity at adjacent floating-point epochs. Exact internal boundaries select the later record; the final endpoint selects the last record. Segment endpoints are inclusive.

Each body's latest covering segment in file order takes precedence. Chains from target and center are composed at their first common ancestor; this avoids unnecessary barycentric cancellation for the geocentric Moon. A missing common ancestor raises an error. A body relative to itself has exactly zero state at every finite time. No light-time, aberration, frame transformation or time-scale conversion occurs in this API.

Structural tests construct small polynomial records directly from the documented layout. Those assertions test algebra and parser behavior; they are not independent astronomical reference values. External accuracy tests consume maintainer data or JPL testpo.440-derived shared vectors with their provenance recorded alongside the vectors.

Open conventions: this foundation provides geometric states in each segment's explicit native frame, currently restricted to J2000. Body IDs are explicit; no automatic substitution of a planet center with its system barycenter occurs.
