# Nirayana

**Build with the sky.** A sidereal ephemeris in pure TypeScript, using NASA JPL
DE440 for planetary positions. The same library is available for Swift and
Python.

It covers planetary positions, calendars and time scales, explicit ayanamsa
anchors, sidereal time, chart angles, Sun and Moon rise and set, and global
solar and lunar eclipse searches. It runs in browsers and in the latest
Node LTS releases, 22, 24 and 26, with no dependencies.

## Install

```sh
npm install nirayana
curl -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp
```

The JPL data file (33 MB, years 1850 to 2149) is a separate download. No
kernel is packaged.

## Use

```js
import { Ayanamsa, Instant } from 'nirayana';
import { openEphemerisSync } from 'nirayana/node';

const eph = openEphemerisSync('de440s.bsp');
const t = Instant.fromCalendar(1969, 10, 30, 6.5); // 29 October, 10:30 pm in Los Angeles
const lahiri = new Ayanamsa('lahiri', { anchorMode: 'reference_j2000' });

for (const name of ['sun', 'moon', 'saturn']) {
  console.log(name, eph.position(name, t, { zodiac: lahiri }).longitude.toFixed(3));
}
```

```text
sun 193.227
moon 70.230
saturn 11.932
```

In a browser, fetch the data file and pass its bytes to `new Ephemeris(bytes)`.

Input time is UT1, not UTC. The Lahiri values here are fitted to a reference
implementation at J2000, not a published definition. See the
[project README](https://github.com/nirayana/nirayana) for conventions,
accuracy checks and measured limitations.

## Licence

Code is MIT. The translated ERFA routines are BSD-3-Clause, and attributed
historical numeric tables are CC-BY-4.0. See LICENSE and NOTICE.
