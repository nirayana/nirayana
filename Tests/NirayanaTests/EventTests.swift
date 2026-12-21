// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana

private let eventRoot = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
private func eventKernel() throws -> Ephemeris { try Ephemeris(url: eventRoot.appendingPathComponent("tests/data/de440-test.bsp")) }
private func eventEpoch(_ month: Int = 3, _ day: Int = 21, _ hour: Double = 0) throws -> Instant {
    try Instant(year: 2026,month: month,day: day,hour: hour,deltaT: ConstantDeltaT(69))
}
private func eventShift(_ time: Instant,_ seconds: Double) throws -> Instant {
    try Instant(ut: time.ut.addingSeconds(seconds),deltaT: ConstantDeltaT(time.deltaTSeconds))
}
private func eventElapsed(_ a: Instant,_ b: Instant) -> Double {
    Double(a.ut.dayNumber-b.ut.dayNumber)*86400+(a.ut.hour-b.ut.hour)*3600
}
private func eventTime(_ result: EventResult) throws -> Instant {
    guard case .event(let time) = result else { throw EventError.invalidInput("expected crossing") }
    return time
}

private func eventOptions(_ raw: [String: Any]) -> EventOptions {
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
        grazingToleranceDegrees: raw["grazing_tolerance_degrees"] as? Double ?? 1e-09)
}

@Test func eventStatusesAndDirections() throws {
    let eph = try eventKernel(), start = try eventEpoch(6)
    for body in [Body.sun,.moon] { for latitude in [0.0,45,-45,60,-60,80,-80,90,-90] {
        let observer = try Observer(latitude: latitude,longitude: 0)
        let pair = try [eph.nextRise(body,after: start,at: observer),eph.nextSet(body,after: start,at: observer)]
        let sampled = try (0...48).map { try eph.eventAltitude(body,at: eventShift(start,Double($0)*1800),observer: observer).clearance }
        for (index,result) in pair.enumerated() {
            switch result {
            case .event(let time):
                #expect(eventElapsed(time,start) > 0 && eventElapsed(time,start) <= 86400)
                #expect(abs(try eph.eventAltitude(body,at: time,observer: observer).clearance) < 1e-7)
                let a = try eph.eventAltitude(body,at: eventShift(time,-1),observer: observer).clearance
                let b = try eph.eventAltitude(body,at: eventShift(time,1),observer: observer).clearance
                #expect(index == 0 ? a < 0 && b > 0 : a > 0 && b < 0)
            case .alwaysAbove: #expect(sampled.min()! > 0)
            case .alwaysBelow: #expect(sampled.max()! < 0)
            case .noEvent(let reason):
                #expect(reason == .oppositeEventOnly)
                #expect(sampled.min()! < 0 && sampled.max()! > 0)
            }
        }
    } }
}

@Test func eventWindowAndOppositeCrossing() throws {
    let eph = try eventKernel(), start = try eventEpoch(), observer = try Observer(latitude: 0,longitude: 0)
    let rise = try eventTime(eph.nextRise(.sun,after: start,at: observer))
    #expect(try eph.nextRise(.sun,after: rise,at: observer,windowDays: 0.2) == .alwaysAbove)
    let end = try eventTime(eph.nextRise(.sun,after: start,at: observer,windowDays: eventElapsed(rise,start)/86400))
    #expect(abs(eventElapsed(end,rise)) < 1e-4)
    let lunarRise = try eventTime(eph.nextRise(.moon,after: start,at: observer))
    let lunarSet = try eventTime(eph.nextSet(.moon,after: start,at: observer))
    let after = try eventShift(lunarRise,60), window = (eventElapsed(lunarSet,after)+3600)/86400
    #expect(try eph.nextRise(.moon,after: after,at: observer,windowDays: window) == .noEvent(.oppositeEventOnly))
}

@Test func eventTangencyAndClosePair() throws {
    let eph = try eventKernel(), start = try eventEpoch(6,20,12), observer = try Observer(latitude: 66.56,longitude: 0)
    func altitude(_ seconds: Double) throws -> Double {
        try eph.eventAltitude(.sun,at: eventShift(start,seconds),observer: observer,
                              options: EventOptions(disc: .center,refraction: .none)).center
    }
    var low = 40000.0, high = 47000.0
    for _ in 0..<65 {
        let a = (2*low+high)/3, b = (low+2*high)/3
        if try altitude(a) < altitude(b) { high = b } else { low = a }
    }
    let tangent = try altitude((low+high)/2)
    let options = EventOptions(disc: .center,refraction: .none,horizonDegrees: tangent)
    #expect(try eph.nextRise(.sun,after: start,at: observer,options: options) == .noEvent(.tangency))
    #expect(try eph.nextSet(.sun,after: start,at: observer,options: options) == .noEvent(.tangency))
    let close = EventOptions(disc: .center,refraction: .none,horizonDegrees: tangent+0.001)
    let rise = try eventTime(eph.nextRise(.sun,after: start,at: observer,options: close))
    let setting = try eventTime(eph.nextSet(.sun,after: start,at: observer,options: close))
    #expect(eventElapsed(rise,setting) > 0 && eventElapsed(rise,setting) < 600)
    let fine = EventOptions(disc: .center,refraction: .none,horizonDegrees: tangent+0.001,scanStepSeconds: 60)
    let fineRise = try eventTime(eph.nextRise(.sun,after: start,at: observer,options: fine))
    #expect(abs(eventElapsed(rise,fineRise)) < 1e-4)
}

@Test func dailyLunarBatchAndExplicitOptions() throws {
    let eph = try eventKernel(), start = try eventEpoch(3,1), observer = try Observer(latitude: 45,longitude: 0)
    let days = try eph.riseSetSeries(.moon,start: start.ut,days: 31,at: observer,deltaT: ConstantDeltaT(69))
    #expect(days.contains { $0.rise == .noEvent(.oppositeEventOnly) })
    for day in days.prefix(2) {
        #expect(try day.rise == eph.nextRise(.moon,after: day.start,at: observer))
        #expect(try day.set == eph.nextSet(.moon,after: day.start,at: observer))
    }
    let zero = try eph.nextRise(.sun,after: start,at: observer,options: EventOptions(pressureHpa: 0))
    #expect(try zero == eph.nextRise(.sun,after: start,at: observer,options: EventOptions(refraction: .none)))
    #expect(throws: EventError.self) { try Observer(latitude: 91,longitude: 0) }
    #expect(throws: EventError.self) { try eph.nextRise(.mars,after: start,at: observer) }
    #expect(throws: EventError.self) { try eph.nextRise(.sun,after: start,at: observer,options: EventOptions(pressureHpa: -1)) }
}

@Test func coverageAppliesToAllScientificEntryPoints() throws {
    let eph = try eventKernel(), outside = try Instant(year: 1980,month: 1,day: 1), observer = try Observer(latitude: 0,longitude: 0)
    for body in [Body.sun,.meanNode,.trueNode] {
        #expect(throws: SPKError.self) { try eph.position(body,at: outside) }
    }
    #expect(throws: SPKError.self) { try eph.state(target: 399,center: 399,at: outside) }
    #expect(throws: SPKError.self) { try eph.positions([],at: outside) }
    #expect(throws: SPKError.self) { try eph.nextRise(.sun,after: outside,at: observer) }
    #expect(throws: SPKError.self) { try eph.nextSet(.moon,after: outside,at: observer) }
    #expect(throws: SPKError.self) { try eph.eventAltitude(.sun,at: outside,observer: observer) }
    #expect(throws: SPKError.self) { try eph.riseSetSeries(.sun,start: outside.ut,days: 1,at: observer) }
    #expect(eph.coverage.description.contains("1990-01-01"))
    #expect(eph.coverage.description.contains("2030-01-01"))
}

@Test func independentJPLHorizonEvents() throws {
    let eph = try eventKernel()
    let text = try String(contentsOf: eventRoot.appendingPathComponent("tests/vectors/events-horizons.jsonl"),encoding: .utf8)
    var count = 0, maximumSeconds = 0.0, maximumArcsec = 0.0
    for line in text.split(separator: "\n") {
        let row = try JSONSerialization.jsonObject(with: Data(line.utf8)) as! [String: Any]
        let input = row["input"] as! [String: Any], conventions = row["conventions"] as! [String: Any]
        let model = conventions["delta_t_model"] as! [String: Any], delta = try ConstantDeltaT(model["seconds"] as! Double)
        let after = try Instant(ut: input["after_ut_jd"] as! Double,deltaT: delta)
        let observer = try Observer(latitude: input["latitude"] as! Double,longitude: input["longitude"] as! Double,elevationM: input["elevation_m"] as! Double)
        let options = eventOptions(conventions), body = Body(rawValue: input["body"] as! String)!
        let result = row["fn"] as! String == "rise"
            ? try eph.nextRise(body,after: after,at: observer,options: options,deltaT: delta)
            : try eph.nextSet(body,after: after,at: observer,options: options,deltaT: delta)
        let expected = row["expect"] as! [String: Any], jd = expected["ut_jd"] as! [String: Any]
        let target = try Instant(ut: JulianDate(dayNumber: jd["day_number"] as! Int,hour: jd["hour"] as! Double),deltaT: delta)
        let actual = try eventTime(result)
        if abs(observer.latitude) < 60 {
            let error = abs(eventElapsed(actual,target)); maximumSeconds = max(maximumSeconds,error)
            #expect(error <= 2)
        } else {
            let error = abs(try eph.eventAltitude(body,at: target,observer: observer,options: options).clearance)*3600
            maximumArcsec = max(maximumArcsec,error); #expect(error <= 2)
        }
        count += 1
    }
    #expect(count > 100)
    print("JPL event keys: \(count); maximum \(maximumSeconds) s below 60 degrees; \(maximumArcsec) arcsec at higher latitudes")
}


@Test func kernelIndependentOrientationBeyondCoverage() throws {
    let eph = try eventKernel(), location = try Observer(latitude: 45,longitude: 0)
    for year in [1200,1980,2050,2800] {
        let time = try Instant(year: year,month: 1,day: 1)
        let direct = try time.angles(latitude: 45,longitude: 0)
        #expect(try direct == eph.angles(at: time,latitude: 45,longitude: 0))
        #expect(try [direct] == eph.angleSeries(at: [time],latitude: 45,longitude: 0))
        #expect(try time.siderealTime() == eph.siderealTime(at: time))
        #expect(throws: SPKError.self) { try eph.position(.sun,at: time) }
        #expect(throws: SPKError.self) { try eph.nextRise(.sun,after: time,at: location) }
    }
}
