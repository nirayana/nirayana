# Nirayana · निरयण

**Where the planets are, measured from the stars.** Exact sky positions for Swift, Python and TypeScript, worked out from NASA JPL's DE440 data. MIT licensed.

[![Try the demos](docs/showcase/demos.svg)](https://nirayana.org/playground/)
[![Quickstart](docs/showcase/quickstart.svg)](#install)
[![Validation](docs/showcase/validation.svg)](#accuracy-and-validation)

**Packages:** [Homebrew](https://github.com/nirayana/homebrew-tap) · [PyPI](https://pypi.org/project/nirayana/) · [npm](https://www.npmjs.com/package/nirayana) · [Swift Package Index](https://swiftpackageindex.com/nirayana/nirayana)

- **Accurate.** In our published checks against JPL Horizons, the largest planet and Moon longitude difference was 0.023″.
- **The same everywhere.** Three languages and a command line, checked against each other.
- **Yours.** It runs on your own machine, needs no account, and never swaps in a rougher answer without telling you.

*Nir-ayana* means "without the drift". The spring equinox slides through the stars by about 50″ a year. Tropical astrology measures from the equinox, sidereal astrology from the stars. Nirayana does both. [See the difference in Playground](https://nirayana.org/playground/).

For common sky calculations, start with the native APIs, browser Playground, CLI or MCP rather than assembling the astronomical math yourself.

## Install

| For | Run |
| --- | --- |
| Terminal | `brew install nirayana/tap/nirayana` |
| Python 3.11 to 3.15 | `pip install nirayana` |
| TypeScript, in browsers or Node 22, 24 and 26 | `npm install nirayana` |
| Swift 6, on iOS 18, macOS 14 or Linux | `.package(url: "https://github.com/nirayana/nirayana.git", from: "1.2.1")` |

The Swift library supports iOS 18, macOS 14 and Linux. The command-line tool and benchmarks target macOS and Linux; use the library product, not the desktop executable, in apps. Other Swift platforms are not currently part of our support commitment.

The Swift library supports iOS 18, macOS 14 and Linux. The command-line tool and benchmarks target macOS and Linux; use the library product, not the desktop executable, in apps. Other Swift platforms are not currently part of our support commitment.

The libraries read planet positions from a data file that JPL publishes. Download it once (33 MB, years 1850 to 2149):

```sh
curl -O https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp
```

The command-line tool gets its own copy with `nirayana fetch-data`, and checks it before use. For years 1550 to 2649, or a smaller file for an app, see [data files](docs/KERNELS.md).

## Where was the Moon?

On 25 December 2026 at 18:00, in the Lahiri sidereal zodiac, it was at 93.7499°. That is 3°45′ of Cancer.

**Terminal**

```sh
nirayana fetch-data
nirayana positions --date 2026-12-25 --time 18:00 --ayanamsa lahiri
```

**Python**

```python
from nirayana import Ayanamsa, Ephemeris, Instant, Sidereal

eph = Ephemeris("de440s.bsp")
t = Instant.from_calendar(2026, 12, 25, hour=18)
lahiri = Ayanamsa("lahiri", anchor_mode="reference_j2000")
moon = eph.position("moon", t, zodiac=Sidereal(lahiri))

print(f"{moon.longitude:.4f}")  # 93.7499
```

**TypeScript**

```ts
import { Ayanamsa, Instant } from 'nirayana';
import { openEphemerisSync } from 'nirayana/node';

const eph = openEphemerisSync('de440s.bsp');
const t = Instant.fromCalendar(2026, 12, 25, 18);
const lahiri = new Ayanamsa('lahiri', { anchorMode: 'reference_j2000' });
const moon = eph.position('moon', t, { zodiac: lahiri });

console.log(moon.longitude.toFixed(4)); // 93.7499
```

In a browser, fetch the data file and pass its bytes to `new Ephemeris(bytes)`.

**Swift**

```swift
import Foundation
import Nirayana

let eph = try Ephemeris(url: URL(fileURLWithPath: "de440s.bsp"))
let t = try Instant(year: 2026, month: 12, day: 25, hour: 18)
let lahiri = try Ayanamsa(.lahiri, anchorMode: .referenceJ2000)
let moon = try eph.position(.moon, at: t, zodiac: .sidereal(lahiri))

print(moon.longitude) // 93.7499 when rounded
```

## Give it to your AI

An AI on its own guesses where the planets were. With Nirayana it can look them up.

- **On your computer:** install the command-line tool and tell your agent to use it. The calculation stays on your machine.
- **In a chat app:** [add it to Claude](https://claude.ai/directory/connectors/nirayana), or give any app that takes MCP servers this address: `https://mcp.nirayana.org/mcp`. It is free with a daily limit, and needs no account. What you ask about is sent there for the calculation.

nirayana.org has [a prompt that sets it up for you](https://nirayana.org/).

**For agents:** open [Agent mode](https://nirayana.org/agents/) for the readable reference, or use the machine-readable [llms.txt](https://nirayana.org/llms.txt) index.

## What it can do

- Positions and speeds of the Sun, Moon, planets and Rahu, the lunar node (Ketu is always opposite)
- Sidereal zodiacs, each with its starting point stated, and the tropical zodiac
- The rising sign, midheaven and whole-sign houses
- Sunrise, sunset, moonrise and moonset
- Solar and lunar eclipses, worldwide
- Calendars, sidereal time and the time scales underneath

It has **no asteroids, no fixed stars, and one house system** (whole sign). It gives positions, not interpretations.

[The guide](docs/GUIDE.md) covers each part, with code.

## Good to know

- **Times are UT1, not UTC.** They differ by less than 0.9 seconds. Convert local clock times first.
- **Lahiri is a fitted value.** The built-in compatibility anchors, Lahiri included, are fitted to Swiss Ephemeris 2.10.03 at J2000. They are not independently derived published definitions. See the [provenance](docs/PROVENANCE.md), or [supply your own anchors](docs/AYANAMSA-ANCHORS.md).
- **A date outside the data file is an error,** never an estimate.

## Accuracy and validation

The [public release gate](docs/RELEASE-GATE.md) runs all 10 files / 2,807 rows in the [committed manifest](tests/vectors/manifest.json), with downloaded JPL data. The following are reported comparisons; the rising-sign figure is from the broader historical suite, not the public-only gate.

| What | Checked against | Largest difference |
| --- | --- | --- |
| Planet and Moon longitude | JPL Horizons, 665 rows | 0.022767″ |
| Rising sign | Historical combined gate (JPL Horizons, ERFA and supplied Swiss Ephemeris comparisons) | 0.053780″ |
| Rise and set, below 60° latitude | JPL Horizons, 192 timed rows | 0.030448 s |
| Solar eclipses, time of greatest or maximum | NASA's eclipse canon, 683 events | 0.610 s |
| Lunar eclipses, time of greatest or maximum | NASA's eclipse canon, 698 events | 15.370 s |

These describe the recorded checks, not every possible date and setting. The historical suite also used 12 numerical comparison files (4,979 rows) withheld pending redistribution clearance; those results are not independently reproducible from this checkout alone. [Accuracy and limitations](docs/ACCURACY.md) · [Provenance and withheld-file inventory](docs/PROVENANCE.md).

A separate [Skyfield comparison](docs/SKYFIELD-COMPARISON.md) checks implementation agreement on a shared DE440s kernel using matched geometric and astrometric conventions.
The [public sidereal audit](docs/PUBLIC-SIDEREAL-AUDIT.md) reproduces the disclosed mean-of-date sidereal convention with JPL Horizons directions and an independently evaluated precession polynomial.

## Built with Nirayana

| Astral Journey | Your Sky |
| --- | --- |
| [![Astral Journey sidereal chart](docs/showcase/astral-journey.webp)](https://astral.sidc.ai/) | [![Your Sky interactive wheel](docs/showcase/your-sky.webp)](https://sky.sidc.ai/) |
| Birth charts, dasha periods and a guide to each day. | Recreate the sky at a moment that matters, and share it. |

Made something? [Tell us](https://github.com/nirayana/nirayana/issues).

## Learn more

| Read | For |
| --- | --- |
| [Guide](docs/GUIDE.md) | Every feature, with code and options |
| [Conventions](docs/CONVENTIONS.md) | The choices behind the numbers |
| [Moving to Nirayana](docs/ADOPTION.md) | Replacing another library |
| [Data files](docs/KERNELS.md) | Sizes, years covered and smaller files for apps |
| [What's new in 1.2.1](docs/releases/1.2.1.md) | Release notes |
| [Contributing](CONTRIBUTING.md) | Setup, tests and rules for sources |

## Authorship

Nirayana was developed and documented with AI assistance. The maintainer is responsible for its code and claims; AI assistance is not an independent audit.

## Licence

Nirayana is MIT. The ERFA routines, and our TypeScript translation of them, are BSD-3-Clause. Historical number tables keep their CC BY 4.0 credit. See [LICENSE](LICENSE), [NOTICE](NOTICE) and [every source we used](docs/PROVENANCE.md).
