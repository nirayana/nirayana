// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

func adoptionProbe(url: URL, profile: Bool, audit: Bool = false, values: Bool = false) throws {
    let ephemeris = try Ephemeris(url: url)
    let observer = try Observer(latitude: 45, longitude: 0)
    let start = try CalendarDate(year: 2025, month: 1, day: 1).toJulianDate()
    if values {
        var roots: [[Double]] = []
        for day in try ephemeris.riseSetSeries(.sun,start: start,days: 365,at: observer) {
            for result in [day.rise,day.set] {
                guard case .event(let t) = result else { throw EventError.convergence }
                roots.append([Double(t.ut.dayNumber),t.ut.hour])
            }
        }
        let orientation = try [1800,2000,2200].map { year in
            let t = try Instant(year: year,month: 1,day: 1)
            let o = t.earthOrientation()
            return [o.meanObliquity,o.trueObliquity,o.nutationLongitude,o.nutationObliquity]
        }
        print(String(decoding: try JSONSerialization.data(withJSONObject: ["roots":roots,"orientation":orientation],options: [.sortedKeys]),as: UTF8.self))
        return
    }
    if audit {
        var reports: [[String: Any]] = []
        for latitude in [0.0,45,60,64.1466,-78.4645] {
            let site = try Observer(latitude: latitude,longitude: 0)
            let fast = try ephemeris.riseSetSeries(.sun,start: start,days: 365,at: site)
            let scan = try ephemeris.riseSetSeries(.sun,start: start,days: 365,at: site,options: EventOptions(searchStrategy: .scan))
            var changes = 0, statusChanges = 0, maximum = 0.0, residual = 0.0
            for (a,b) in zip(fast,scan) {
                for (x,y) in [(a.rise,b.rise),(a.set,b.set)] {
                    if case .event(let first) = x, case .event(let last) = y {
                        let seconds = Double(first.ut.dayNumber-last.ut.dayNumber)*86400+(first.ut.hour-last.ut.hour)*3600
                        if seconds != 0 { changes += 1 }
                        maximum = max(maximum,abs(seconds))
                        residual = max(residual,abs(try ephemeris.eventAltitude(.sun,at: first,observer: site).clearance))
                    } else if x != y { statusChanges += 1 }
                }
            }
            reports.append(["latitude":latitude,"days":365,"changed_split_times":changes,
                            "status_changes":statusChanges,"maximum_seconds":maximum,"maximum_clearance_degrees":residual])
            guard maximum <= 1e-6, statusChanges == 0 else {
                throw EventError.invalidInput("predictive series differs beyond its time tolerance")
            }
        }
        print(String(decoding: try JSONSerialization.data(withJSONObject: reports,options: [.sortedKeys]),as: UTF8.self))
        return
    }
    if profile {
        var checksum = 0.0
        for _ in 0..<1000 {
            for day in try ephemeris.riseSetSeries(.sun, start: start, days: 365, at: observer) {
                if case .event(let time) = day.rise { checksum += time.ut.hour }
            }
        }
        print(checksum)
        return
    }
    var output: [[String: Any]] = []
    for run in 0..<5 {
        for operation in ["sun_year", "angles_year"] {
            let clock = ContinuousClock(), beginning = clock.now
            var checksum = 0.0
            if operation == "sun_year" {
                for day in try ephemeris.riseSetSeries(.sun, start: start, days: 365, at: observer) {
                    for result in [day.rise, day.set] {
                        if case .event(let time) = result { checksum += time.ut.hour }
                    }
                }
            } else {
                for day in 0..<365 {
                    let time = try Instant(ut: start.addingSeconds(Double(day)*86400))
                    checksum += try time.angles(latitude: 45, longitude: 0).ascendant
                }
            }
            let elapsed = beginning.duration(to: clock.now).components
            output.append(["operation": operation, "run": run,
                           "seconds": Double(elapsed.seconds)+Double(elapsed.attoseconds)/1e18,
                           "checksum": checksum])
        }
    }
    print(String(decoding: try JSONSerialization.data(withJSONObject: output, options: [.sortedKeys]), as: UTF8.self))
}
