// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

func eclipseProbe(kernelURL: URL) throws {
    let ephemeris = try Ephemeris(url: kernelURL)
    let args = CommandLine.arguments
    if args.contains("--eclipse-benchmark") {
        var output: [[String: Any]] = []
        for years in [1,100] {
            let start = try Instant(year: 2000,month: 1,day: 1)
            let end = try Instant(year: 2000+years,month: 1,day: 1)
            for body in [EclipseBody?.some(.solar),.some(.lunar),nil] {
                for run in 0..<3 {
                    let clock = ContinuousClock(), begin = ContinuousClock.now
                    let events = try ephemeris.eclipses(from: start,through: end,body: body)
                    let duration = begin.duration(to: clock.now).components
                    output.append(["years":years,"body":body?.rawValue ?? "both","run":run,"count":events.count,
                                   "seconds":Double(duration.seconds)+Double(duration.attoseconds)/1e18])
                }
            }
        }
        print(String(decoding: try JSONSerialization.data(withJSONObject: output,options: [.sortedKeys]),as: UTF8.self))
        return
    }
    let index = args.firstIndex(of: "--eclipses")!
    let requests = try String(contentsOfFile: args[index+1],encoding: .utf8)
    for line in requests.split(separator: "\n") {
        let row = try JSONSerialization.jsonObject(with: Data(line.utf8)) as! [String: Any]
        let model = try ConstantDeltaT(row["delta_t"] as? Double ?? 0)
        let start = try Instant(ut: row["start"] as! Double,deltaT: model)
        let end = try Instant(ut: row["end"] as! Double,deltaT: model)
        let options = EclipseOptions(shadowEnlargement: ShadowEnlargement(rawValue: row["shadow_enlargement"] as? String ?? "danjon")!,
            earthFlattening: row["earth_flattening"] as? Double ?? 1.0/298.257223563,
            moonLongitudeOffsetArcsec: row["moon_longitude_offset_arcsec"] as? Double ?? 0,
            moonLatitudeOffsetArcsec: row["moon_latitude_offset_arcsec"] as? Double ?? 0,
            scanStepDays: row["scan_step_days"] as? Double ?? 2)
        let body = (row["body"] as? String).flatMap(EclipseBody.init(rawValue:))
        let events = try ephemeris.eclipses(from: start,through: end,body: body,options: options,deltaT: model)
        let values: [[String: Any]] = events.map { ["body":$0.body.rawValue,"kind":$0.kind.rawValue,
             "tt_day":$0.time.tt.dayNumber,"tt_hour":$0.time.tt.hour,
             "ut_day":$0.time.ut.dayNumber,"ut_hour":$0.time.ut.hour] }
        print(String(decoding: try JSONSerialization.data(withJSONObject: ["id":row["id"]!,"events":values],options: [.sortedKeys]),as: UTF8.self))
    }
}
