# TypeScript package

`typescript/` is a pure TypeScript port of the Swift and Python library. It has no
runtime dependencies and uses no WebAssembly. Install it
with `npm install nirayana`. The latest Node LTS releases, 22, 24 and 26, run it and
the tests.

## Use

The core takes the kernel as an `ArrayBuffer` or `Uint8Array` and copies it.
It uses ECMAScript globals only, so it runs in browsers:

```ts
import { Ayanamsa, Ephemeris, Instant, Observer } from 'nirayana';

const kernel = await (await fetch('/de440-app.bsp')).arrayBuffer();
const eph = new Ephemeris(kernel);
const t = Instant.fromCalendar(2026, 3, 21, 12); // UT1, not UTC.

const moon = eph.position('moon', t);
const lahiri = new Ayanamsa('lahiri', { anchorMode: 'reference_j2000' });
const chart = eph.positions(['sun', 'moon', 'mars'], t, { zodiac: lahiri });
const angles = t.angles({ latitude: 27.15, longitude: 78, zodiac: lahiri });

const rise = eph.nextRise('sun', t, new Observer(27.15, 78), { pressureHpa: 1010 });
if (rise.status === 'event') console.log(rise.time.ut.value);

const eclipse = eph.nextSolarEclipse(t);
console.log(moon.longitude, chart.length, angles.ascendant, eclipse?.kind);
```

Node code can read a file through a separate entry point:

```ts
import { openEphemeris, openEphemerisSync } from 'nirayana/node';

const eph = await openEphemeris('/path/to/de440.bsp');
```

Full DE440 occupies about 114 MiB of memory. For a browser, serve a subset made
with `tools/subset_spk.py`; see [KERNELS.md](KERNELS.md).

## Differences from Python and Swift

Defaults, units, conventions and errors are the same. The API differs only in form:

- Properties and options are camelCase. String values are those of Python and
  the vector files, such as `'mean_of_date'`, `'upper_limb'` and `'true_node'`.
- Options, the zodiac, the delta T model and the search window share one
  optional object. It must be a plain object: unknown names, class instances and
  inherited properties throw the module's typed error instead of being ignored.
- `nextRise` and `nextSet` return a union discriminated by `status`: `time`
  exists only on `'event'`, and `reason` only on `'no_event'`.
- `nextSolarEclipse` and `nextLunarEclipse` return `undefined` when the window
  holds none.
- Result records are `readonly` in the types but not frozen at run time.
  Class instances, such as `Instant` and `Observer`, are frozen.
- A `rotationRadiansPerSecond` that moves the observer faster than light throws
  `PositionError`; Python raises a plain `ValueError`.

## ERFA translation

`src/erfa/` is a modified form of ERFA 2.0.1, translated from `Sources/CERFA`
with coefficients and order of evaluation kept. It remains BSD-3-Clause. The
tests compare every table with the C source.

| File | C sources |
| --- | --- |
| `astrometry.ts` | ab.c, ld.c, pdp.c and pxp.c |
| `cioLocatorTables.ts` | s06.c |
| `constants.ts` | erfam.h |
| `dtdb.ts` | dtdb.c |
| `dtdbTable.ts` | dtdb.c |
| `fundamentalArguments.ts` | fal03.c, falp03.c, faf03.c, fad03.c, faom03.c, fame03.c, fave03.c, fae03.c, fama03.c, faju03.c, fasa03.c, faur03.c and fapa03.c |
| `nutation.ts` | nut00a.c and nut06a.c |
| `nutationTables.ts` | nut00a.c |
| `precession.ts` | obl06.c, pfw06.c and p06e.c (general precession only) |
| `rotation.ts` | fw2m.c, ir.c, rx.c and rz.c |
| `siderealTime.ts` | anp.c, era00.c, gmst06.c, gst06.c, bpn2xy.c, eors.c and s06.c |

## Checks

```sh
cd typescript
npm ci
npm test
```

- `test/vectors.test.ts` runs every file in `tests/vectors/` with the tolerances
  and profiles of [RELEASE-GATE.md](RELEASE-GATE.md), and prints passed, failed
  and not-run counts for each. A file withheld from the manifest, or a row outside
  the committed subset, is reported as skipped and never as passed. A missing file
  that the manifest lists, or a row left out with full DE440, is a failure.
- Full DE440 comes from `NIRAYANA_DE440` or the cache in KERNELS.md, after a size
  and SHA-256 check. Otherwise, or with `NIRAYANA_DE440=` set empty, the tests
  use the committed 1990–2030 subset. Nothing is downloaded. CI uses the subset
  on every push and full DE440 on main, tags and manual runs.
- `test/deltaT.test.ts` checks that future delta T continues the observed value and
  rate, follows the specified rule and closes on the parabola. These are structural
  checks, not evidence of future accuracy.
- `test/options.test.ts` checks that input which cannot be honoured fails.
- `test/node.test.ts` checks both `nirayana/node` loaders with paths, URLs, missing
  files and files that are not SPK.
- `test/erfa.test.ts` compares every coefficient table with `Sources/CERFA`.
- `test/package.test.ts` runs the core in a realm without Node or browser globals.
- `bench/typescript_parity.py` compares the port with Python, and each translated
  routine with reference ERFA 2.0.1, on random inputs.
  This is parity evidence, not an accuracy check.

With full DE440, every row of every file passes. Over the complete development set
the largest enforced errors equal those already published for Swift and Python:
0.053780″ on the Ascendant, 0.030448 s on Horizons rise and set below 60°, and
15.370 s on lunar eclipses.

Parity with Python over 35,301 random cases on full DE440, most from 1800 to 2200:

| Quantity | Largest difference |
| --- | --- |
| SPK states, distances, calendar, eclipse times, default options | 0 |
| Delta T | 5.7×10⁻¹⁴ s |
| TT, TDB | 6.4×10⁻¹² s |
| UT1 from TT | 8.0×10⁻¹³ s |
| Ecliptic and equatorial longitude or latitude | 6.3×10⁻¹³ ° |
| Longitude or latitude rate | 4.5×10⁻¹⁰ °/day |
| Ascendant, midheaven, ARMC | 4.0×10⁻¹¹ ° |
| Sidereal time | 3.1×10⁻⁹ s |
| Rise and set times | 5.0×10⁻⁷ s (solver tolerance 10⁻⁶ s) |
| Event statuses, reasons, eclipse types and counts | no mismatch |

ECMAScript does not fix the last digits of `Math.sin` and similar functions, so
results can differ between engines by a similar amount.
