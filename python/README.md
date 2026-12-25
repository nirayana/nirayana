# Nirayana

**Build with the sky.** A sidereal ephemeris for Python 3.11 to 3.15, using
NASA JPL DE440 for planetary positions. The same library is available for Swift and TypeScript.

It covers planetary positions, calendars and time scales, explicit ayanamsa
anchors, sidereal time, chart angles, Sun and Moon rise and set, and global
solar and lunar eclipse searches.

## Install

```sh
pip install nirayana
curl -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp
```

The JPL data file (33 MB, years 1850 to 2149) is a separate download. No
kernel is packaged.

## Use

```python
from nirayana import Ayanamsa, Ephemeris, Instant, Sidereal

eph = Ephemeris("de440s.bsp")
t = Instant.from_calendar(1969, 10, 30, 6.5)  # 29 October, 10:30 pm in Los Angeles
lahiri = Sidereal(Ayanamsa("lahiri", anchor_mode="reference_j2000"))

bodies = ["sun", "moon", "saturn"]
for name, p in zip(bodies, eph.positions(bodies, t, zodiac=lahiri)):
    print(f"{name:7} {p.longitude:8.3f}°")
```

```text
sun      193.227°
moon      70.230°
saturn    11.932°
```

Input time is UT1, not UTC. The Lahiri values here are fitted to a reference
implementation at J2000, not a published definition. See the
[project README](https://github.com/nirayana/nirayana) for conventions,
accuracy checks and measured limitations.

## Licence

Code is MIT. Attributed historical numeric tables retain their CC-BY-4.0
notice; the combined distribution records both licences. ERFA is BSD-3-Clause,
provided through pyerfa.
