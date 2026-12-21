// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

private struct ProbeAnchorKey: Decodable {
    struct Input: Decodable { let name: AyanamsaName; let utJd: Double }
    struct Conventions: Decodable {
        struct Model: Decodable { let seconds: Double }
        let deltaTModel: Model
    }
    let id: String
    let input: Input
    let conventions: Conventions
}

@main struct Probe {
    static func main() throws {
        guard CommandLine.arguments.count >= 2 else {
            throw NSError(domain: "NirayanaProbe", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: "provide a kernel path"])
        }
        if CommandLine.arguments.contains("--latitude-benchmark") || CommandLine.arguments.contains("--latitude-values") {
            try latitudeProbe(url: URL(fileURLWithPath: CommandLine.arguments[1]), values: CommandLine.arguments.contains("--latitude-values"))
            return
        }
        if CommandLine.arguments.contains("--adoption-benchmark") || CommandLine.arguments.contains("--profile-events") || CommandLine.arguments.contains("--adoption-audit") || CommandLine.arguments.contains("--adoption-values") {
            try adoptionProbe(url: URL(fileURLWithPath: CommandLine.arguments[1]), profile: CommandLine.arguments.contains("--profile-events"), audit: CommandLine.arguments.contains("--adoption-audit"), values: CommandLine.arguments.contains("--adoption-values"))
            return
        }
        if CommandLine.arguments.contains("--eclipses") || CommandLine.arguments.contains("--eclipse-benchmark") {
            try eclipseProbe(kernelURL: URL(fileURLWithPath: CommandLine.arguments[1]))
            return
        }
        if CommandLine.arguments.contains("--storage") {
            try storageProbe(url: URL(fileURLWithPath: CommandLine.arguments[1]))
            return
        }
        if CommandLine.arguments.contains("--profile-positions") {
            let eph = try Ephemeris(url: URL(fileURLWithPath: CommandLine.arguments[1]))
            var checksum = 0.0
            for index in 0..<300_000 {
                let instant = try Instant(ut: JulianDate(dayNumber: 2451545,hour: Double(index)*0.00001),deltaT: ConstantDeltaT(64))
                checksum += try eph.position(.moon,at: instant).longitude
            }
            print(checksum)
            return
        }
        let kernel = try SPK(url: URL(fileURLWithPath: CommandLine.arguments[1]))
        if CommandLine.arguments.contains("--events") || CommandLine.arguments.contains("--event-benchmark") {
            try eventProbe(kernelURL: URL(fileURLWithPath: CommandLine.arguments[1]),
                           benchmark: CommandLine.arguments.contains("--event-benchmark"))
            return
        }
        if CommandLine.arguments.contains("--angles") || CommandLine.arguments.contains("--angle-benchmark") {
            try angleProbe(kernelURL: URL(fileURLWithPath: CommandLine.arguments[1]),
                           benchmark: CommandLine.arguments.contains("--angle-benchmark"))
            return
        }
        if let index = CommandLine.arguments.firstIndex(of: "--ayanamsa-vectors"), index + 1 < CommandLine.arguments.count {
            let text = try String(contentsOfFile: CommandLine.arguments[index + 1], encoding: .utf8)
            let decoder = JSONDecoder()
            decoder.keyDecodingStrategy = .convertFromSnakeCase
            for line in text.split(separator: "\n") {
                let key = try decoder.decode(ProbeAnchorKey.self, from: Data(line.utf8))
                let instant = try Instant(ut: key.input.utJd, deltaT: ConstantDeltaT(key.conventions.deltaTModel.seconds))
                let values = try [false, true].map { nutation in
                    try Ayanamsa(key.input.name, includeNutation: nutation, anchorMode: .referenceJ2000).degrees(at: instant)
                }
                let data = try JSONSerialization.data(withJSONObject: ["id": key.id, "values": values], options: [.sortedKeys])
                print(String(decoding: data, as: UTF8.self))
            }
            return
        }
        if CommandLine.arguments.contains("--positions") || CommandLine.arguments.contains("--apparent-benchmark") {
            let ephemeris = try Ephemeris(url: URL(fileURLWithPath: CommandLine.arguments[1]))
            if CommandLine.arguments.contains("--apparent-benchmark") {
                let count = 10_000
                let clock = ContinuousClock()
                var results: [[String: Any]] = []
                for mode in ["default_moon", "default_mix", "no_frame", "geometric", "time_only"] {
                    let options = PositionOptions(lightTime: mode != "geometric", solarDeflection: mode != "geometric",
                                                  aberration: mode != "geometric", precessionNutation: mode.hasPrefix("default"))
                    var checksum = 0.0
                    let start = clock.now
                    for index in 0..<count {
                        let instant = try Instant(ut: JulianDate(dayNumber: 2451545, hour: Double(index)*0.001),
                                                  deltaT: ConstantDeltaT(64.0))
                        if mode == "time_only" { checksum += instant.tdbMinusTTSeconds }
                        else {
                            let bodies: [Body] = [.sun, .moon, .mercury, .venus, .mars, .jupiter, .saturn, .uranus, .neptune, .pluto]
                            let body: Body = mode == "default_mix" ? bodies[index % bodies.count] : .moon
                            checksum += try ephemeris.position(body, at: instant, options: options).longitude
                        }
                    }
                    let duration = start.duration(to: clock.now).components
                    let seconds = Double(duration.seconds)+Double(duration.attoseconds)/1e18
                    results.append(["mode": mode, "count": count, "seconds": seconds,
                                    "positions_per_second": Double(count)/seconds, "checksum": checksum])
                }
                let bodies: [Body] = [.sun, .moon, .mercury, .venus, .mars, .jupiter, .saturn, .uranus, .neptune, .pluto]
                for mode in ["scalar_same_instant", "batch_same_instant", "scalar_series", "batch_series"] {
                    var checksum = 0.0
                    let start = clock.now
                    if mode.hasSuffix("same_instant") {
                        for index in 0..<(count / bodies.count) {
                            let instant = try Instant(ut: JulianDate(dayNumber: 2451545, hour: Double(index)*0.001),
                                                      deltaT: ConstantDeltaT(64))
                            let values = mode.hasPrefix("batch") ? try ephemeris.positions(bodies, at: instant)
                                : try bodies.map { try ephemeris.position($0, at: instant) }
                            for value in values { checksum += value.longitude }
                        }
                    } else {
                        let instants = try (0..<count).map { index in
                            try Instant(ut: JulianDate(dayNumber: 2451545, hour: Double(index)*0.001),
                                        deltaT: ConstantDeltaT(64))
                        }
                        let values = mode.hasPrefix("batch") ? try ephemeris.positionSeries(.moon, at: instants)
                            : try instants.map { try ephemeris.position(.moon, at: $0) }
                        for value in values { checksum += value.longitude }
                    }
                    let duration = start.duration(to: clock.now).components
                    let seconds = Double(duration.seconds)+Double(duration.attoseconds)/1e18
                    results.append(["mode": mode, "count": count, "seconds": seconds,
                                    "positions_per_second": Double(count)/seconds, "checksum": checksum])
                }
                let data = try JSONSerialization.data(withJSONObject: results, options: [.sortedKeys])
                print(String(decoding: data, as: UTF8.self))
            } else {
                let epoch = try JulianDate(2451545.0)
                for index in 0..<12 {
                    let instant = try Instant(ut: JulianDate(dayNumber: 2451545 + index*401, hour: 12.123456789), deltaT: ConstantDeltaT(64))
                    for body in Body.allCases {
                        for mode in 0..<8 {
                            let options = PositionOptions(origin: mode == 7 && body != .meanNode && body != .trueNode ? .heliocentric : .geocentric,
                                frame: mode == 5 ? .equatorial : .ecliptic, equinox: mode == 6 ? .meanOfDate : .trueOfDate,
                                lightTime: mode != 1, solarDeflection: mode != 2, aberration: mode != 3, precessionNutation: mode != 4)
                            let definition = try Ayanamsa(.lahiri, epoch: epoch, epochDegrees: 23.0, includeNutation: index % 2 == 1)
                            let zodiac: Zodiac = index % 3 == 0 ? .sidereal(definition,
                                convention: index % 2 == 0 ? .meanEquinox : .apparent) : .tropical
                            let value = try ephemeris.position(body, at: instant, zodiac: zodiac, options: options)
                            let row: [String: Any] = ["body": body.rawValue, "day_number": instant.ut.dayNumber,
                                "hour": instant.ut.hour, "mode": mode, "index": index,
                                "position": [value.longitude, value.latitude, value.distance,
                                             value.longitudeSpeed, value.latitudeSpeed, value.distanceSpeed],
                                "ayanamsa": definition.degrees(at: instant)]
                            let data = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
                            print(String(decoding: data, as: UTF8.self))
                        }
                    }
                }
            }
            return
        }
        if CommandLine.arguments.contains("--time") {
            for year in stride(from: -1000, through: 3000, by: 25) {
                for month in [1, 4, 7, 10] {
                    for hour in [0.0, 12.123456789, 23.999999999999996] {
                        for calendar in CalendarSystem.allCases {
                            let date = try CalendarDate(year: year, month: month, day: 1,
                                                        hour: hour, calendar: calendar)
                            let ut = try date.toJulianDate()
                            let instant = try Instant(ut: ut)
                            let restored = try ut.toCalendar(calendar)
                            let row: [String: Any] = ["year": year, "month": month,
                                "hour": hour, "calendar": calendar.rawValue,
                                "day_number": ut.dayNumber, "weekday": ut.dayOfWeek,
                                "round_trip_exact": restored == date,
                                "delta_t_seconds": instant.deltaTSeconds,
                                "tdb_minus_tt_seconds": instant.tdbMinusTTSeconds,
                                "tt_day": instant.tt.dayNumber, "tt_hour": instant.tt.hour,
                                "tdb_day": instant.tdb.dayNumber, "tdb_hour": instant.tdb.hour]
                            let data = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
                            print(String(decoding: data, as: UTF8.self))
                        }
                    }
                }
            }
            return
        }
        if CommandLine.arguments.contains("--benchmark") {
            let count = 100_000
            var checksum = 0.0
            let clock = ContinuousClock()
            let start = clock.now
            for i in 0..<count {
                let state = try kernel.state(target: 301, center: 399,
                                             tdbSeconds: Double(i) * 100.0)
                checksum += state.position[0]
            }
            let elapsed = start.duration(to: clock.now).components
            let seconds = Double(elapsed.seconds) + Double(elapsed.attoseconds) / 1e18
            let row: [String: Any] = ["count": count, "seconds": seconds,
                "states_per_second": Double(count) / seconds, "checksum": checksum]
            let data = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
            print(String(decoding: data, as: UTF8.self))
            return
        }
        for i in 0..<100 {
            let seconds = -300_000_000.0 + Double(i) * 9_000_001.25
            for target in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 199, 299, 301, 399] {
                let state = try kernel.state(target: target, center: 399, tdbSeconds: seconds)
                let row: [String: Any] = ["tdb_seconds": seconds, "target": target,
                    "center": 399, "position": state.position, "velocity": state.velocity]
                let data = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
                print(String(decoding: data, as: UTF8.self))
            }
        }
    }
}
