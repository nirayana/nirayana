# Native Horizons local sidereal diagnostic

These observations include Horizons IAU76/80 and Earth-orientation corrections.
M3 specifies IAU 2006/2000A without polar motion, so this is a convention
diagnostic, not an acceptance test. No offsets are fitted to these residuals.
See M3-REPORT.md for the separate frame-aligned JPL vector comparison.

| Latitude | Count | Max absolute difference (s) | P99 (s) | Count > 0.01 s |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 36 | 0.0155086984151 | 0.0155086984151 | 12 |
| 27.15 | 36 | 0.0144564184112 | 0.0144564184112 | 12 |
| -33.9 | 36 | 0.0127758504064 | 0.0127758504064 | 6 |
| 66.56 | 36 | 0.0662912448647 | 0.0662912448647 | 36 |
| -66.56 | 36 | 0.0604212695876 | 0.0604212695876 | 36 |
| 80 | 36 | 0.12330401042 | 0.12330401042 | 36 |
| -80 | 36 | 0.163310995134 | 0.163310995134 | 36 |
| 89 | 36 | 1.72463736487 | 1.72463736487 | 36 |
| -89 | 36 | 1.54686519715 | 1.54686519715 | 36 |
