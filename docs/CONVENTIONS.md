# Conventions for adoption

Choose conventions explicitly when comparing engines. Numerical agreement alone
does not identify a physical model. Angles are degrees, distances au, rates per
day; input UT means UT1. TT and TDB are separate split Julian dates. No leap
seconds or UTC approximation are silently applied.

| Decision | Nirayana behaviour | Alternative | Measured difference / consequence |
| --- | --- | --- | --- |
| Sidereal longitude | Mean-equinox of date longitude minus ayanamsa; longitude nutation excluded, for bodies and angles. | Select `apparent` to retain longitude nutation. | Up to 12.4″ for bodies and 9.7″ for Ascendant/MC in supplied comparisons. Tropical defaults remain apparent. |
| Ayanamsa epoch | Caller supplies a TT epoch and mean offset. Five opt-in `reference_j2000` anchors are **fitted to a reference implementation at J2000, not published**. | A directly sourced historical definition, when verified, will be primary. | 230 supplied keys: maximum 0.00100495″. Fits inherit reference precession choices; they are not an independent derivation of Lahiri from the Calendar Reform Committee report. |
| ΔT | Published historical tables as fitted at tidal acceleration −25.85 arcsec/century², without rescaling for the loaded ephemeris. Default historical edition is Addendum 2020, with pinned observed data and documented extrapolation. | Ephemeris-specific rescaling; DE440's tidal acceleration is −25.936. Callers can provide another immutable model. | Maintainer-measured effect of that rescaling choice: 0 s from 1950 on, 0.098 s at 1900, 0.78 s at 1800, 29.5 s at 1000, 232 s at −720. An optional adjustment is not implemented in this release. |
| Mean node | Published IERS 2003 / Simon et al. polynomial via ERFA; nutation follows the output frame. | Classical Meeus/ELP polynomial and another frame convention. | Maintainer's largest reference residual 0.31″; accepted comparison bound 0.5″. No coefficient fit. |
| Node distance | Both node directions return zero distance and radial rate. | Assign the Moon's distance. | Radial quantities represent a direction without a material body; reference node radial fields are not compared. |
| Heliocentric origin | Sun's barycentric position at reception time; target at retarded time if light time is enabled. Aberration uses the Sun's barycentric velocity at reception. Solar self-deflection is omitted. | Simultaneous geometric geometry, or another solar-observer apparent convention. | Supplied Mercury/Venus/Mars residual up to 0.641672″, despite passing geometric/frame probes. This does not establish the reference's internal algorithm. Primary JPL checks keep their own accuracy bounds. |
| Rise/set disc and horizon | Upper limb, geometric horizon 0°, Bennett refraction, fixed pressure 1010 hPa, temperature 10°C; elevation alone enables neither dip nor inferred pressure. | Centre, vacuum, constant refraction, explicit atmosphere-derived pressure or geometric dip. | Upper limb plus refraction versus centre in vacuum moves sunrise by 4.2 min at low latitude, 6.4 min at 40–60°, 16.9 min beyond 60° (maintainer measurements, combined effect). Separate option study: [M4 conventions](M4-CONVENTIONS.md). |
| Refraction law | Bennett apparent-altitude formula: R = (P/1010)(283/(273+T)) / [60 tan((a + 7.31/(a+4.4))π/180)] degrees; input altitude clamped to [−1°,89°]. | An extended Bennett-type law with different low-altitude behaviour. | Reference spread up to 7.613603 s with refraction, 0.131001 s without; high-latitude altitude residuals 56.56859″ and 0.74267″. Release comparison bounds of 10 s / 60″ apply only to those refracted reference rows. P=0 means vacuum; T=0 is retained exactly. |
| Event status | First requested crossing after start; `always_above`/`always_below` only if no crossing or tangency occurs. `no_event` distinguishes `opposite_event_only` and `tangency`. | One ambiguous “circumpolar / not found” code. | A real Vostok moonrise 1.86 days into a two-day window was wrongly labelled always-below in an earlier reference key; direct altitude sampling confirmed Nirayana. |
| Lunar shadow | Danjon 1.01 enlargement by default. | Select Chauvenet, 1.02 × 0.998340. | Borderline penumbral events and types can change; exact canon counts/types match with the declared Danjon convention. See [M5 report](M5-REPORT.md). |
| Coverage | Angles, sidereal time, calendars, ΔT and ayanamsa require no kernel. Position and event methods enforce typed kernel coverage errors, including necessary internal probes. | Silent analytic substitution or treating angle methods as kernel-limited. | No substitution. Eclipses need a 1000 s endpoint margin. Kernel-independent functions remain usable outside the file's dates. |
| Sidereal time | IAU 2006/2000A GST and IAU 2006 GMST. | Older or different sidereal-time implementation. | Agreement with ERFA to 1.3×10⁻⁹ s; supplied independent reference drift reaches 0.127 s after about 2030. |
| Longitude input | Finite longitude is normalized modulo 360 for angles and sidereal time. | Reject longitude outside a preferred interval. | 400° equals 40° exactly in the normalization check. Non-finite inputs and undefined/polar geometry still raise typed errors. |
| Speeds | Full central differences of the public position at ±60 s by default, configurable. | Other rate conventions. | Reference residuals stayed flat across 10–3600 s steps; these reference rates are informational by maintainer instruction. JPL-derived rate bounds remain enforced. |

## Known divergences and resolved reference-side findings

The table above is the release divergence register. These are investigated
model choices, not evidence that any engine is universally more accurate.
All raw supplied files remain unchanged and hash-pinned; the release gate
shows informational measurements separately from enforced checks.

Three earlier disagreements were resolved on the reference side:

1. **ΔT tidal rescaling:** at year 1000 the 2016 knot is 1467.654 s. The
   reference gave 1463.504 s with its −25.80 setting, and exactly the published
   knot when set to −25.85. The 4.154 s residual was an ephemeris-dependent
   adjustment, not a transcription error. The separately investigated
   2016-versus-2020 table edition difference remains documented in
   [the ΔT audit](DELTA-T-AUDIT.md). This was a mistaken comparison, not a
   claim that offering tidal rescaling is intrinsically incorrect.
2. **Sidereal-time drift:** ERFA confirms Nirayana's IAU model; reference
   differences after about 2030 are not used to change the IAU result. The
   updated sidereal-time keys use ERFA, and supplied angle keys stop at 2050.
3. **Search-span status:** the reference conflated an event beyond its own
   search interval with circumpolar geometry. Corrected keys and direct
   altitude sampling support the four-status contract above. An opposite
   crossing or tangent contact can never become an “always” result.

The historical/future ΔT diagnostic file is intentionally not an accuracy
oracle for the selected published model. Near-term agreement was reported
within 0.21 s over 1850–2026; the earlier `match_endpoint` join differed by
about 4.8 s at 2030, 90 s at 2100 and 232 s at 2200, and older epochs also
depend on table edition and tidal setting. The default future join is now
`match_value_and_rate` (see [TIME.md](TIME.md)).
The release report evaluates every such row and displays its actual residual.
Explicit `ConstantDeltaT` in position keys isolates ephemeris comparisons.
