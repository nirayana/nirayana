# SPDX-License-Identifier: MIT
"""Optional DE440s cross-engine experiment; not a release gate."""
import argparse
import hashlib
from importlib.metadata import version
from pathlib import Path
import platform
import math

import numpy as np
from nirayana import Ephemeris, Instant, ConstantDeltaT
from skyfield.api import load, load_file

VERSIONS = {
    "nirayana": "1.2.0", "skyfield": "1.53", "jplephem": "2.24",
    "numpy": "2.6.0", "pyerfa": "2.0.1.5", "sgp4": "2.27",
    "certifi": "2026.11.20",
}
SHA256 = "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2"
EPOCHS = ((1900, 1, 1), (1950, 7, 1), (2000, 1, 1),
          (2026, 12, 27), (2100, 7, 1), (2140, 1, 1))
BODIES = dict(sun=10, moon=301, mercury=1, venus=2, mars=4,
              jupiter=5, saturn=6, uranus=7, neptune=8, pluto=9)
AU_KM = 149597870.7


def arcsec_difference(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0) * 3600.0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel", type=Path)
    args = parser.parse_args()
    for package, expected in VERSIONS.items():
        if version(package) != expected:
            raise SystemExit(f"{package}: expected {expected}, found {version(package)}")
    with args.kernel.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != SHA256:
            raise SystemExit("Expected the pinned JPL de440s.bsp")
    print("Python", platform.python_version(), platform.platform())
    print("Pinned packages:", VERSIONS)
    print("Kernel SHA256:", SHA256)
    nr = Ephemeris(str(args.kernel))
    sf = load_file(str(args.kernel))
    ts = load.timescale(builtin=True)
    print("date_UT1 body geometric_position_km geometric_velocity_km_s "
          "astrometric_RA_arcsec astrometric_Dec_arcsec astrometric_range_km")
    rows = []
    for y, m, d in EPOCHS:
        # Fixed model isolates the experiment from historical/predicted Earth rotation.
        epoch = Instant.from_calendar(y, m, d, hour=12, delta_t=ConstantDeltaT(69))
        t = ts.tdb_jd(*epoch.tdb.parts)  # identical split TDB, not a UTC approximation
        earth = sf[399].at(t)
        for body, target in BODIES.items():
            ns = nr.state(target, 399, at=epoch)
            sv = (sf[target] - sf[399]).at(t)
            p = nr.position(body, epoch, origin="geocentric", frame="equatorial",
                            equinox="true_of_date", precession_nutation=False,
                            light_time=True, aberration=False, solar_deflection=False,
                            planet_reference="barycenter")
            observed = earth.observe(sf[target])
            ra, dec, distance = observed.radec()
            residuals = (
                float(np.linalg.norm(np.array(ns.position) - sv.position.km)),
                float(np.linalg.norm(np.array(ns.velocity) - sv.velocity.km_per_s)),
                arcsec_difference(p.longitude, ra.hours * 15.0),
                abs(p.latitude - dec.degrees) * 3600.0,
                abs(p.distance * AU_KM - distance.km),
            )
            if not all(math.isfinite(x) for x in residuals):
                raise SystemExit("Non-finite residual")
            rows.append((f"{y:04}-{m:02}-{d:02}", body, *residuals))
    for row in rows:
        print(row[0], row[1], *(f"{x:.12g}" for x in row[2:]))
    print(f"Rows: {len(rows)}")
    for column, label in enumerate(("geometric_position_km", "geometric_velocity_km_s",
                                  "astrometric_RA_arcsec", "astrometric_Dec_arcsec",
                                  "astrometric_range_km"), start=2):
        row = max(rows, key=lambda r: r[column])
        print(f"Max {label}: {row[column]:.12g} ({row[0]} {row[1]})")
    sf.close()


if __name__ == "__main__":
    main()
