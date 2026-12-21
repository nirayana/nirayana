# M4 measured convention effects

Baseline: 2026 March/June/December 21, longitude 0°, constant ΔT 69 s, upper limb, Bennett, 1010 hPa, 10 °C, zero horizon, sea level, no dip. Each choice changes only the named setting. Dip and standard-atmosphere rows compare against the 2000 m no-dip baseline. Positive March-rise shifts mean later. These are model sensitivities, not accuracy keys.

| Body | Choice | March rise shift at 0° / 45° / 60° (s) | Largest absolute rise/set shift over three dates at 0° / 45° / 60° (s) |
| --- | --- | --- | --- |
| sun | Disc center | +64.187 / +90.689 / +128.188 | 70.877 / 110.130 / 218.217 |
| sun | No refraction | +137.883 / +194.806 / +275.333 | 150.365 / 237.830 / 472.853 |
| sun | Constant 34 arcmin refraction | +1.910 / +2.698 / +3.814 | 2.083 / 3.308 / 6.687 |
| sun | Pressure 900 hPa | +15.017 / +21.218 / +29.993 | 16.376 / 26.002 / 52.473 |
| sun | Temperature 0 C | -5.051 / -7.136 / -10.088 | 5.508 / 8.751 / 17.705 |
| sun | Temperature 20 C | +4.706 / +6.649 / +9.399 | 5.132 / 8.151 / 16.471 |
| sun | Horizon +1 degree | +280.539 / +396.333 / +560.113 | 305.932 / 481.797 / 942.821 |
| sun | Elevation 2000 m, no dip | +0.000 / +0.000 / +0.000 | 0.000 / 0.000 / 0.001 |
| sun | Add dip at 2000 m | -405.593 / -573.344 / -811.167 | 442.342 / 712.125 / 1530.185 |
| sun | Standard-atmosphere pressure at 2000 m | +29.358 / +41.481 / +58.634 | 32.016 / 50.810 / 102.353 |
| sun | Scan step 60 seconds | +0.000 / +0.000 / -0.000 | 0.000 / 0.000 / 0.000 |
| sun | Derivative step 1 second | +0.000 / -0.000 / +0.000 | 0.000 / 0.000 / 0.000 |
| moon | Disc center | +69.961 / +100.604 / +151.614 | 75.048 / 115.816 / 217.156 |
| moon | No refraction | +148.450 / +213.280 / +320.870 | 157.552 / 243.221 / 454.422 |
| moon | Constant 34 arcmin refraction | +2.056 / +2.960 / +4.469 | 2.182 / 3.382 / 6.399 |
| moon | Pressure 900 hPa | +16.168 / +23.271 / +35.120 | 17.160 / 26.584 / 50.238 |
| moon | Temperature 0 C | -5.438 / -7.829 / -11.822 | 5.771 / 8.946 / 16.939 |
| moon | Temperature 20 C | +5.067 / +7.294 / +11.010 | 5.377 / 8.333 / 15.764 |
| moon | Horizon +1 degree | +302.028 / +433.037 / +649.230 | 320.551 / 492.871 / 909.620 |
| moon | Elevation 2000 m, no dip | +0.081 / +0.116 / +0.175 | 0.086 / 0.134 / 0.252 |
| moon | Add dip at 2000 m | -436.738 / -632.704 / -966.202 | 463.520 / 727.308 / 1439.782 |
| moon | Standard-atmosphere pressure at 2000 m | +31.609 / +45.485 / +68.619 | 33.547 / 51.949 / 98.036 |
| moon | Scan step 60 seconds | +0.000 / +0.000 / +0.000 | 0.000 / 0.000 / 0.000 |
| moon | Derivative step 1 second | -0.000 / -0.000 / -0.000 | 0.000 / 0.000 / 0.000 |

12 comparisons have no event; these are omitted from numeric maxima, not treated as zero.
- ('moon', 0, 6, 'set', 'Add dip at 2000 m', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Constant 34 arcmin refraction', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Derivative step 1 second', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Disc center', 'no_event', 'event')
- ('moon', 0, 6, 'set', 'Elevation 2000 m, no dip', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Horizon +1 degree', 'no_event', 'event')
- ('moon', 0, 6, 'set', 'No refraction', 'no_event', 'event')
- ('moon', 0, 6, 'set', 'Pressure 900 hPa', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Scan step 60 seconds', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Standard-atmosphere pressure at 2000 m', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Temperature 0 C', 'no_event', 'no_event')
- ('moon', 0, 6, 'set', 'Temperature 20 C', 'no_event', 'no_event')
