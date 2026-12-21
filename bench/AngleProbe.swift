// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

func angleProbe(kernelURL: URL, benchmark: Bool) throws {
    let ephemeris = try Ephemeris(url: kernelURL)
    func emit(_ object: Any) throws {
        let data = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
        print(String(decoding: data, as: UTF8.self))
    }
    if benchmark {
        let clock = ContinuousClock()
        var timings: [[String: Any]] = []
        for latitude in [27.15, 85.0] {
            for batch in [false, true] {
                var checksum = 0.0
                let windows = 500, start = clock.now
                for window in 0..<windows {
                    let instants = try (0..<121).map { minute in
                        try Instant(ut: JulianDate(dayNumber: 2451545 + window, hour: 11.0 + Double(minute)/60.0),
                                    deltaT: ConstantDeltaT(64))
                    }
                    let values = batch ? try ephemeris.angleSeries(at: instants, latitude: latitude, longitude: 78)
                        : try instants.map { try $0.angles(latitude: latitude, longitude: 78) }
                    for value in values { checksum += value.ascendant + value.mc + value.armc + value.wholeSignCusps[0] }
                }
                let elapsed = start.duration(to: clock.now).components
                let seconds = Double(elapsed.seconds) + Double(elapsed.attoseconds)/1e18
                timings.append(["latitude": latitude, "mode": batch ? "batch" : "scalar", "count": windows*121,
                                "seconds": seconds, "angles_per_second": Double(windows*121)/seconds, "checksum": checksum])
            }
        }
        try emit(timings)
        return
    }
    let names: [AyanamsaName] = [.lahiri, .krishnamurti, .raman, .faganBradley, .yukteshwar]
    for year in [1850, 2000, 2145] {
        for month in [3, 6, 9, 12] {
            for hour in [0.0, 6.123456789, 12.0, 18.999999999] {
                for (index, latitude) in [0.0, 27.15, -33.9, 66.56, -66.56, 80, -80, 85, -85, 89, -89].enumerated() {
                    let deltaT = [0.0, -1.0, 64.0, 6400.0][index % 4]
                    let instant = try Instant(ut: CalendarDate(year: year, month: month, day: 21, hour: hour).toJulianDate(),
                                              deltaT: ConstantDeltaT(deltaT))
                    for mode in 0..<11 {
                        let longitude = Double(index)*78.123 - 360.0
                        let zodiac: Zodiac = mode == 0 ? .tropical : .sidereal(try Ayanamsa(names[(mode-1)%5],
                            includeNutation: index % 2 == 1, anchorMode: .referenceJ2000),
                            convention: mode > 5 ? .apparent : .meanEquinox)
                        let value = try instant.angles(latitude: latitude, longitude: longitude, zodiac: zodiac)
                        let values = try [value.ascendant, value.mc, value.armc,
                            instant.siderealTime(kind: .mean, longitude: longitude),
                            instant.siderealTime(kind: .apparent, longitude: longitude)] + value.wholeSignCusps
                        try emit(["day_number": instant.ut.dayNumber, "hour": instant.ut.hour, "delta_t": deltaT,
                                  "latitude": latitude, "longitude": longitude, "mode": mode,
                                  "nutation": index % 2 == 1, "values": values])
                    }
                }
            }
        }
    }
}
