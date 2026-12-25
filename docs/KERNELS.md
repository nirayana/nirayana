# Kernels and application memory

All dates below are native TDB endpoints. Requests need room for internal
light-time/rate probes; eclipse intervals require a 1000-second endpoint
margin. File sizes are exact, in bytes, not compressed download estimates.

| File | Coverage | Bytes |
| --- | --- | ---: |
| Committed offline test subset | 1990-01-01 through 2030-01-01 | 4,360,192 |
| DE440s (small official kernel) | 1849-12-26 through 2150-01-22 | 32,726,016 |
| DE440 (full official kernel) | 1549-12-31 through 2650-01-25 | 119,799,808 |
| Project-generated 1800–2200 subset | 1800-01-01 through 2200-01-01 | 43,544,576 |

The 1800–2200 subset's endpoint is January 1, so it cannot validate a June
2200 key. Select exact dates required by the application, with probe margins,
and do not interpret a rounded year label as whole-year coverage. The whole
years in DE440s are 1850 to 2149, and in DE440 1550 to 2649.

```sh
python tools/fetch_de440.py de440s.bsp
python tools/fetch_de440.py de440.bsp
python tools/subset_spk.py /path/to/de440.bsp /outside/repository/de440-1800-2200.bsp \
  --start-jd 2378496.5 --end-jd 2524593.5 \
  --targets 1,2,3,4,5,6,7,8,9,10,199,299,301,399
```

Keep all required body centres. This writes original coefficient records
without refitting or interpolating and also writes a provenance manifest.
Do not commit large kernels. The download utility verifies pinned size and
SHA-256 on download and reuse; a mismatch raises an error. It does not replace
a suspect cache silently. The release cache is keyed by that same hash.

An open Swift Ephemeris retains **one copied coefficient store**, not a
memory-mapped file. For the committed small subset this is exactly 4,360,192
bytes, plus 14 segment descriptors, the target index, coverage data and object
headers. `kernel.storageByteCount` exposes that exact buffer size. Python
similarly retains immutable `bytes`. Swift's input copy protects it from
externally mutable Data storage; opening can temporarily involve two
kernel-sized allocations.

The M6 macOS probe grew from 5,980,160 to 15,253,504 resident bytes after
opening and evaluating one position: **9,273,344 bytes of process growth**.
This includes Foundation/runtime/code pages and allocator retention, so it
must not be presented as the Ephemeris object's exact retained size. It is a
single macOS observation, not an iPhone memory measurement. The official
small DE440s coefficient buffer alone is 32,726,016 bytes; use the table when
choosing a bundle footprint.

M6 builds passed for iOS 18 arm64 device and arm64 simulator using Xcode's
26.5 SDKs and Swift 6.3.3. CI builds both targets without signing. Eight Swift
concurrent tasks execute 2,048 calls through the same immutable Ephemeris and
compare every result exactly with a serial baseline under Swift 6 language
mode. There is no shared mutable position or orientation cache.
