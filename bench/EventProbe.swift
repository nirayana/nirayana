// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

func eventOptions(_ raw: [String: Any]) -> EventOptions {
    EventOptions(disc: EventDisc(rawValue: raw["disc"] as? String ?? "upper_limb")!,
        refraction: EventRefraction(rawValue: raw["refraction"] as? String ?? "bennett")!,
        pressureModel: EventPressure(rawValue: raw["pressure_model"] as? String ?? "fixed")!,
        horizonDip: raw["horizon_dip"] as? Bool ?? false,
        pressureHpa: raw["pressure_hpa"] as? Double ?? 1010.0,
        temperatureC: raw["temperature_c"] as? Double ?? 10.0,
        horizonDegrees: raw["horizon_degrees"] as? Double ?? 0.0,
        constantRefractionDegrees: raw["constant_refraction_degrees"] as? Double ?? 0.5666666666666667,
        earthRadiusM: raw["earth_radius_m"] as? Double ?? 6378137.0,
        earthFlattening: raw["earth_flattening"] as? Double ?? 0.0033528106647474805,
        rotationRadiansPerSecond: raw["rotation_radians_per_second"] as? Double ?? 7.292115e-05,
        dipRadiusM: raw["dip_radius_m"] as? Double ?? 6378137.0,
        sunRadiusKm: raw["sun_radius_km"] as? Double ?? 695700.0,
        moonRadiusKm: raw["moon_radius_km"] as? Double ?? 1737.4,
        scanStepSeconds: raw["scan_step_seconds"] as? Double ?? 3600.0,
        derivativeStepSeconds: raw["derivative_step_seconds"] as? Double ?? 10.0,
        timeToleranceSeconds: raw["time_tolerance_seconds"] as? Double ?? 1e-06,
        grazingToleranceDegrees: raw["grazing_tolerance_degrees"] as? Double ?? 1e-09,
        searchStrategy: EventSearchStrategy(rawValue: raw["search_strategy"] as? String ?? "automatic")!)
}

func eventProbe(kernelURL: URL, benchmark: Bool) throws {
    let ephemeris = try Ephemeris(url: kernelURL)
    func emit(_ object: Any) throws {
        print(String(decoding: try JSONSerialization.data(withJSONObject: object,options: [.sortedKeys]),as: UTF8.self))
    }
    if benchmark {
        for body in [Body.sun,.moon] {
            let clock = ContinuousClock(), observer = try Observer(latitude: 45,longitude: 0)
            let beginning = try CalendarDate(year: 2025,month: 1,day: 1).toJulianDate()
            let start = clock.now
            let days = try ephemeris.riseSetSeries(body,start: beginning,days: 365,at: observer)
            let duration = start.duration(to: clock.now).components
            let seconds = Double(duration.seconds)+Double(duration.attoseconds)/1e18
            var count = 0, checksum = 0.0
            for day in days { for value in [day.rise,day.set] {
                if case .event(let time) = value { count += 1; checksum += time.ut.value }
            } }
            try emit(["body":body.rawValue,"days":days.count,"seconds":seconds,"days_per_second":365/seconds,
                      "events":count,"checksum":checksum])
        }
        return
    }
    guard let index = CommandLine.arguments.firstIndex(of: "--events"), index+1 < CommandLine.arguments.count else { return }
    let text = try String(contentsOfFile: CommandLine.arguments[index+1],encoding: .utf8)
    for line in text.split(separator: "\n") {
        let row = try JSONSerialization.jsonObject(with: Data(line.utf8)) as! [String: Any]
        let input = row["input"] as! [String: Any], conventions = row["conventions"] as! [String: Any]
        let model = conventions["delta_t_model"] as! [String: Any]
        let delta = try ConstantDeltaT(model["seconds"] as! Double)
        if row["fn"] as! String == "position" {
            let instant = try Instant(ut: input["ut_jd"] as! Double,deltaT: delta)
            let definition = input["zodiac"] as! [String: Any]
            let ayanamsa = try Ayanamsa(AyanamsaName(rawValue: definition["ayanamsa"] as! String)!,
                anchorMode: AyanamsaAnchorMode(rawValue: definition["anchor_mode"] as! String)!)
            let value = try ephemeris.position(Body(rawValue: input["body"] as! String)!,at: instant,zodiac: .sidereal(ayanamsa))
            try emit(["id":row["id"]!,"status":"position","values":[value.longitude,value.latitude]])
            continue
        }
        let after = try Instant(ut: input["after_ut_jd"] as! Double,deltaT: delta)
        let observer = try Observer(latitude: input["latitude"] as! Double,longitude: input["longitude"] as! Double,
                                    elevationM: input["elevation_m"] as! Double)
        let options = eventOptions(conventions), body = Body(rawValue: input["body"] as! String)!
        let result = row["fn"] as! String == "rise"
            ? try ephemeris.nextRise(body,after: after,at: observer,windowDays: input["window_days"] as! Double,options: options,deltaT: delta)
            : try ephemeris.nextSet(body,after: after,at: observer,windowDays: input["window_days"] as! Double,options: options,deltaT: delta)
        let altitude = try ephemeris.eventAltitude(body,at: after,observer: observer,options: options)
        var output: [String: Any] = ["id":row["id"]!,"values":[altitude.center,altitude.semidiameter,altitude.clearance]]
        switch result {
        case .event(let instant): output["status"] = "event"; output["ut_jd"] = instant.ut.value
        case .alwaysAbove: output["status"] = "always_above"
        case .alwaysBelow: output["status"] = "always_below"
        case .noEvent(let reason): output["status"] = "no_event"; output["reason"] = reason.rawValue
        }
        try emit(output)
    }
}
