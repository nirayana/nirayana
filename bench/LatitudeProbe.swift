// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

func latitudeProbe(url: URL, values: Bool) throws {
    let ephemeris = try Ephemeris(url: url)
    let start = try CalendarDate(year: 2025,month: 1,day: 1).toJulianDate()
    var sites: [(String,Double,Double)] = [("Agra",27.15,78.0081),("Reykjavik",64.1466,-21.9426),("Tromso",69.6492,18.9553)]
    let meanMidnight = CommandLine.arguments.contains("--mean-midnight")
    if !meanMidnight { sites += stride(from: 55.0, through: 70.0, by: 2.5).map { ("latitude-\($0)",$0,0) } }
    if values {
        sites += [("Vostok",-78.4645,106.8375),("south-65",-65,0),("north-89.5",89.5,0),("south-89.5",-89.5,0)]
    }
    func packed(_ result: EventResult) -> [String: Any] {
        switch result {
        case .event(let time): return ["status":"event","ut":[Double(time.ut.dayNumber),time.ut.hour]]
        case .alwaysAbove: return ["status":"always_above"]
        case .alwaysBelow: return ["status":"always_below"]
        case .noEvent(let reason): return ["status":"no_event","reason":reason.rawValue]
        }
    }
    var output: [[String: Any]] = []
    for run in 0..<(values ? 1 : 5) {
        for (name,latitude,longitude) in sites {
            let observer = try Observer(latitude: latitude,longitude: longitude)
            let dayStart = try start.addingSeconds(meanMidnight ? -longitude*240 : 0)
            let clock = ContinuousClock(), beginning = clock.now
            let days = try ephemeris.riseSetSeries(.sun,start: dayStart,days: 365,at: observer)
            let elapsed = beginning.duration(to: clock.now).components
            var row: [String:Any] = ["site":name,"latitude":latitude,"longitude":longitude,"run":run,"window_start":meanMidnight ? "local_mean_midnight" : "ut_midnight",
                "seconds":Double(elapsed.seconds)+Double(elapsed.attoseconds)/1e18]
            if values {
                let scan = try ephemeris.riseSetSeries(.sun,start: dayStart,days: 365,at: observer,options: EventOptions(searchStrategy: .scan))
                row["events"] = days.flatMap { [packed($0.rise),packed($0.set)] }
                row["scan"] = scan.flatMap { [packed($0.rise),packed($0.set)] }
                var clearance = 0.0
                for day in days {
                    for result in [day.rise,day.set] {
                        if case .event(let time) = result {
                            clearance = max(clearance,abs(try ephemeris.eventAltitude(.sun,at: time,observer: observer).clearance))
                        }
                    }
                }
                row["maximum_clearance_degrees"] = clearance
            } else {
                row["checksum"] = days.reduce(0.0) { sum,day in
                    sum+[day.rise,day.set].reduce(0.0) { value,result in
                        if case .event(let time) = result { return value+time.ut.hour }
                        return value
                    }
                }
            }
            output.append(row)
        }
    }
    print(String(decoding: try JSONSerialization.data(withJSONObject: output,options: [.sortedKeys]),as: UTF8.self))
}
