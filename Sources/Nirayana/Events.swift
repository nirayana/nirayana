// SPDX-License-Identifier: MIT
import Foundation
import CERFA

public enum EventError: Error, Sendable, Equatable, CustomStringConvertible {
    case invalidInput(String)
    case convergence
    public var description: String {
        switch self {
        case .invalidInput(let message): return message
        case .convergence: return "event root refinement did not converge"
        }
    }
}
public enum EventSearchStrategy: String, Sendable, Codable { case automatic, scan }
public enum EventDisc: String, Sendable, Codable { case upperLimb = "upper_limb", center }
public enum EventRefraction: String, Sendable, Codable { case none, bennett, constant }
public enum EventPressure: String, Sendable, Codable { case fixed, standardAtmosphere = "standard_atmosphere" }
public enum NoEventReason: String, Sendable, Codable {
    case oppositeEventOnly = "opposite_event_only", tangency
}
public enum EventResult: Sendable, Equatable {
    case event(Instant), alwaysAbove, alwaysBelow, noEvent(NoEventReason)
}
public struct RiseSetDay: Sendable, Equatable {
    public let start: Instant
    public let rise: EventResult
    public let set: EventResult
}
public struct EventAltitude: Sendable, Equatable {
    public let center: Double
    public let semidiameter: Double
    public let clearance: Double
}
public struct Observer: Sendable, Equatable {
    public let latitude: Double
    public let longitude: Double
    public let elevationM: Double
    public init(latitude: Double, longitude: Double, elevationM: Double = 0) throws {
        guard latitude.isFinite, abs(latitude) <= 90, longitude.isFinite,
              elevationM.isFinite, (-1000...100000).contains(elevationM) else {
            throw EventError.invalidInput("finite latitude [-90,90], longitude and elevation [-1000,100000] m required")
        }
        self.latitude = latitude; self.longitude = wrapDegrees(longitude); self.elevationM = elevationM
    }
}
public struct EventOptions: Sendable {
    public let disc: EventDisc
    public let refraction: EventRefraction
    public let pressureModel: EventPressure
    public let horizonDip: Bool
    public let pressureHpa: Double
    public let temperatureC: Double
    public let horizonDegrees: Double
    public let constantRefractionDegrees: Double
    public let earthRadiusM: Double
    public let earthFlattening: Double
    public let rotationRadiansPerSecond: Double
    public let dipRadiusM: Double
    public let sunRadiusKm: Double
    public let moonRadiusKm: Double
    public let scanStepSeconds: Double
    public let derivativeStepSeconds: Double
    public let timeToleranceSeconds: Double
    public let grazingToleranceDegrees: Double
    public let searchStrategy: EventSearchStrategy

    public init(disc: EventDisc = .upperLimb,
                refraction: EventRefraction = .bennett,
                pressureModel: EventPressure = .fixed,
                horizonDip: Bool = false,
                pressureHpa: Double = 1010.0,
                temperatureC: Double = 10.0,
                horizonDegrees: Double = 0.0,
                constantRefractionDegrees: Double = 0.5666666666666667,
                earthRadiusM: Double = 6378137.0,
                earthFlattening: Double = 0.0033528106647474805,
                rotationRadiansPerSecond: Double = 7.292115e-05,
                dipRadiusM: Double = 6378137.0,
                sunRadiusKm: Double = 695700.0,
                moonRadiusKm: Double = 1737.4,
                scanStepSeconds: Double = 3600.0,
                derivativeStepSeconds: Double = 10.0,
                timeToleranceSeconds: Double = 1e-06,
                grazingToleranceDegrees: Double = 1e-09,
                searchStrategy: EventSearchStrategy = .automatic) {
        self.disc = disc
        self.refraction = refraction
        self.pressureModel = pressureModel
        self.horizonDip = horizonDip
        self.pressureHpa = pressureHpa
        self.temperatureC = temperatureC
        self.horizonDegrees = horizonDegrees
        self.constantRefractionDegrees = constantRefractionDegrees
        self.earthRadiusM = earthRadiusM
        self.earthFlattening = earthFlattening
        self.rotationRadiansPerSecond = rotationRadiansPerSecond
        self.dipRadiusM = dipRadiusM
        self.sunRadiusKm = sunRadiusKm
        self.moonRadiusKm = moonRadiusKm
        self.scanStepSeconds = scanStepSeconds
        self.derivativeStepSeconds = derivativeStepSeconds
        self.timeToleranceSeconds = timeToleranceSeconds
        self.grazingToleranceDegrees = grazingToleranceDegrees
        self.searchStrategy = searchStrategy
    }
    internal func validate() throws {
        let numbers = [pressureHpa, temperatureC, horizonDegrees, constantRefractionDegrees, earthRadiusM, earthFlattening, rotationRadiansPerSecond, dipRadiusM, sunRadiusKm, moonRadiusKm, scanStepSeconds, derivativeStepSeconds, timeToleranceSeconds, grazingToleranceDegrees]
        guard numbers.allSatisfy({ $0.isFinite }), (0...2000).contains(pressureHpa),
              (-100...100).contains(temperatureC), (-30...89).contains(horizonDegrees),
              (0...5).contains(constantRefractionDegrees), (1e6...1e7).contains(earthRadiusM),
              earthFlattening >= 0, earthFlattening < 0.1, dipRadiusM > 0,
              rotationRadiansPerSecond >= 0, sunRadiusKm > 0, moonRadiusKm > 0,
              (60...3600).contains(scanStepSeconds), (0.1...30).contains(derivativeStepSeconds),
              (1e-8...0.01).contains(timeToleranceSeconds), (0...1e-4).contains(grazingToleranceDegrees) else {
            throw EventError.invalidInput("invalid atmospheric, geometric or search options; see docs/RISE-SET.md")
        }
    }
}

private func horizonThreshold(_ observer: Observer, _ options: EventOptions) throws -> Double {
    var altitude = options.horizonDegrees
    if options.horizonDip {
        altitude -= acos(options.dipRadiusM/(options.dipRadiusM+max(observer.elevationM,0))) * (180.0/Double.pi)
    }
    var pressure = options.pressureHpa
    if options.pressureModel == .standardAtmosphere {
        guard observer.elevationM <= 11000 else {
            throw EventError.invalidInput("standard_atmosphere pressure model is limited to 11000 m")
        }
        pressure = 1013.25 * pow(1.0-(0.0065/288.15)*observer.elevationM,5.25588)
    }
    let correction: Double
    switch options.refraction {
    case .none: correction = 0
    case .constant: correction = options.constantRefractionDegrees
    case .bennett:
        let a = min(89.0,max(-1.0,altitude))
        correction = max(0.0,(pressure/1010.0)*(283.0/(273.0+options.temperatureC)) /
                         (60.0*tan((a+7.31/(a+4.4))*(Double.pi/180.0))))
    }
    return altitude-correction
}

private struct EventGeometry {
    let observer: Observer
    let options: EventOptions
    let sine: Double
    let cosine: Double
    let horizontal: Double
    let vertical: Double
    let threshold: Double
    init(_ observer: Observer, _ options: EventOptions) throws {
        self.observer = observer; self.options = options
        let phi = observer.latitude*(Double.pi/180.0)
        sine = sin(phi); cosine = cos(phi)
        let flattening = options.earthFlattening
        let n = options.earthRadiusM/sqrt(1.0-flattening*(2.0-flattening)*sine*sine)
        horizontal = (n+observer.elevationM)*cosine/1000.0
        vertical = (n*pow(1.0-flattening,2)+observer.elevationM)*sine/1000.0
        threshold = try horizonThreshold(observer,options)
    }
}

private func eventRoot(_ function: (Double) throws -> Double, _ first: Double, _ last: Double,
                       _ tolerance: Double) throws -> Double {
    var low = first, high = last, left = try function(first), right = try function(last)
    var weightedLeft = left, weightedRight = right, previous = Double.infinity, side = 0
    for iteration in 0..<100 {
        if high-low <= tolerance { return (low+high)/2.0 }
        var candidate = low+(high-low)*(-weightedLeft)/(weightedRight-weightedLeft)
        if !(low < candidate && candidate < high) || iteration % 8 == 7 { candidate = (low+high)/2.0 }
        let value = try function(candidate)
        if value == 0 { return candidate }
        if abs(candidate-previous) <= 4*tolerance {
            let a = max(low,candidate-tolerance/2), b = min(high,candidate+tolerance/2)
            if try function(a)*function(b) <= 0 { return (a+b)/2.0 }
        }
        previous = candidate
        if left*value <= 0 {
            high = candidate; right = value; weightedRight = value
            weightedLeft = side == 1 ? weightedLeft*0.5 : left
            side = 1
        } else {
            low = candidate; left = value; weightedLeft = value
            weightedRight = side == -1 ? weightedRight*0.5 : right
            side = -1
        }
    }
    throw EventError.convergence
}

private struct EventSample {
    let altitude: EventAltitude
    let hour: Double
    let declination: Double
    let slope: Double
}

extension Ephemeris {
    /// Topocentric geometric centre altitude, selected limb radius and event clearance, in degrees.
    /// Clearance includes the selected horizon/refraction convention; centre altitude does not.
    public func eventAltitude(_ body: Body, at instant: Instant, observer: Observer,
                              options: EventOptions = EventOptions()) throws -> EventAltitude {
        try options.validate()
        guard body == .sun || body == .moon else { throw EventError.invalidInput("rise/set supports sun and moon") }
        return try preparedAltitude(body,instant,EventGeometry(observer,options))
    }

    private func preparedAltitude(_ body: Body, _ instant: Instant, _ geometry: EventGeometry) throws -> EventAltitude {
        try preparedSample(body, instant, geometry).altitude
    }

    private func preparedSample(_ body: Body, _ instant: Instant, _ geometry: EventGeometry) throws -> EventSample {
        try coverage.require(instant)
        let observer = geometry.observer, options = geometry.options
        let sp = geometry.sine, cp = geometry.cosine
        var flat = [Double](repeating: 0,count: 9), gast = 0.0
        let (uta,utb) = instant.ut.parts, (tta,ttb) = instant.tt.parts
        nirayana_event_context(uta,utb,tta,ttb,&flat,&gast)
        let matrix = (0..<3).map { Array(flat[3*$0..<3*$0+3]) }
        let rawHours = gast*(12.0/Double.pi)+observer.longitude/15.0
        let remainder = rawHours.truncatingRemainder(dividingBy: 24.0)
        let hours = remainder < 0 ? remainder+24.0 : remainder
        let theta = hours*15.0*(Double.pi/180.0)
        let st = sin(theta), ct = cos(theta)
        let site = [geometry.horizontal*ct,geometry.horizontal*st,geometry.vertical]
        let omega = options.rotationRadiansPerSecond
        let velocity = [-omega*site[1],omega*site[0],0.0]
        let inverse = transpose(matrix)
        let offset = StateVector(position: multiply(inverse,site),velocity: multiply(inverse,velocity))
        let positionOptions = PositionOptions(frame: .equatorial)
        let context = try sampleContext([body],instant,positionOptions,.tropical,observerOffset: offset,outputMatrix: matrix)
        let values = try direction(body,context,positionOptions)
        let hour = theta-values[0]*(Double.pi/180.0), declination = values[1]*(Double.pi/180.0)
        let sd = sin(declination), cd = cos(declination), sh = sin(hour), ch = cos(hour)
        let up = sp*sd + cp*cd*ch
        let east = -cd*sh, north = cp*sd-sp*cd*ch
        let altitude = atan2(up,sqrt(east*east+north*north))*(180.0/Double.pi)
        let radius = body == .sun ? options.sunRadiusKm : options.moonRadiusKm
        let ratio = radius/(values[2]*astronomicalUnit)
        guard ratio >= 0, ratio < 1 else { throw EventError.invalidInput("body radius must be smaller than observer distance") }
        let limb = options.disc == .upperLimb ? asin(ratio)*(180.0/Double.pi) : 0.0
        let result = EventAltitude(center: altitude,semidiameter: limb,clearance: altitude+limb-geometry.threshold)
        let denominator = sqrt(east*east+north*north)
        let slope = denominator == 0 ? 0 : -cp*cd*sh/denominator*(360.0/86400.0)
        return EventSample(altitude: result, hour: hour, declination: declination, slope: slope)
    }

    private func solarCrossings(after: Instant, geometry: EventGeometry, model: any DeltaTModel,
                                seeds: [Double]?) throws -> [Double]? {
        let options = geometry.options
        guard options.searchStrategy == .automatic,
              model is ConstantDeltaT || model is DefaultDeltaT else { return nil }
        let standard = EventOptions()
        guard options.earthRadiusM == standard.earthRadiusM,
              options.earthFlattening == standard.earthFlattening,
              options.rotationRadiansPerSecond == standard.rotationRadiansPerSecond,
              options.sunRadiusKm == standard.sunRadiusKm else { return nil }
        func sample(_ seconds: Double) throws -> EventSample {
            try preparedSample(.sun, Instant(ut: after.ut.addingSeconds(seconds), deltaT: model), geometry)
        }
        func conditioned(_ value: EventSample) -> Bool {
            let target = geometry.threshold-value.altitude.semidiameter
            guard abs(target) <= 2, abs(value.declination) <= 25 * .pi/180 else { return false }
            let cosine = (sin(target * .pi/180)-geometry.sine*sin(value.declination)) /
                         (geometry.cosine*cos(value.declination))
            return cosine.isFinite && abs(cosine) < 0.9
        }
        var guesses: [Double]
        if let seeds, seeds.count == 2 { guesses = seeds }
        else {
            let middle = try sample(43200)
            let target = geometry.threshold-middle.altitude.semidiameter
            guard conditioned(middle) else { return nil }
            let cosine = (sin(target * .pi/180)-geometry.sine*sin(middle.declination)) /
                         (geometry.cosine*cos(middle.declination))
            guard abs(cosine) < 0.9 else { return nil }
            let angle = acos(cosine)
            guesses = [-angle, angle].map { hour in
                var difference = (hour-middle.hour).truncatingRemainder(dividingBy: 2 * .pi)
                if difference > .pi { difference -= 2 * .pi }
                if difference < -.pi { difference += 2 * .pi }
                return 43200+difference*(86400/(2 * .pi))
            }
        }
        var roots: [Double] = []
        for index in 0..<2 {
            var time = guesses[index], converged = false
            var previous: (time: Double, value: Double)?
            for _ in 0..<8 {
                guard time.isFinite, time > 600, time < 85800 else { return nil }
                let value = try sample(time)
                guard conditioned(value),
                      (index == 0 ? value.slope : -value.slope) > 0.0005 else { return nil }
                var derivative = value.slope
                if let previous, abs(time-previous.time) > 0.001 {
                    let secant = (value.altitude.clearance-previous.value)/(time-previous.time)
                    if secant*derivative > 0, abs(secant/derivative-1) < 0.1 { derivative = secant }
                }
                let correction = value.altitude.clearance/derivative
                if abs(correction) <= options.timeToleranceSeconds/8 {
                    converged = true
                    break
                }
                guard abs(correction) < 1800 else { return nil }
                previous = (time, value.altitude.clearance)
                time -= correction
            }
            guard converged else { return nil }
            roots.append(time)
        }
        guard abs(roots[0]-roots[1]) > 3600 else { return nil }
        return roots
    }

    private func searchEvents(_ body: Body, after: Instant, observer: Observer, windowDays: Double,
                              options: EventOptions, deltaT: (any DeltaTModel)?, seeds: [Double]? = nil, allowPrediction: Bool = false) throws -> (EventResult,EventResult) {
        try options.validate()
        guard body == .sun || body == .moon else { throw EventError.invalidInput("rise/set supports sun and moon") }
        let window = windowDays*86400.0
        guard window.isFinite, window > 0, window <= 366*86400 else {
            throw EventError.invalidInput("windowDays must be positive and at most 366")
        }
        let model: any DeltaTModel = try deltaT ?? ConstantDeltaT(after.deltaTSeconds)
        func instant(_ seconds: Double) throws -> Instant {
            try Instant(ut: after.ut.addingSeconds(seconds),deltaT: model)
        }
        let step = options.derivativeStepSeconds
        try coverage.require(instant(-step),through: instant(window+step))
        let geometry = try EventGeometry(observer,options)
        if allowPrediction, body == .sun, windowDays == 1,
           let roots = try solarCrossings(after: after, geometry: geometry, model: model, seeds: seeds) {
            return try (.event(instant(roots[0])), .event(instant(roots[1])))
        }
        var samples: [Double: Double] = [:]
        func value(_ seconds: Double) throws -> Double {
            if let value = samples[seconds] { return value }
            let value = try preparedAltitude(body,instant(seconds),geometry).clearance
            samples[seconds] = value
            return value
        }
        func slope(_ seconds: Double) throws -> Double {
            try (value(seconds+step)-value(seconds-step))/(2.0*step)
        }
        let divisions = max(1,Int(ceil(window/options.scanStepSeconds)))
        var extrema: [Double] = [], left = 0.0, prior = try slope(0)
        for index in 1...divisions {
            let right = window*Double(index)/Double(divisions), current = try slope(right)
            if prior*current < 0 {
                extrema.append(try eventRoot(slope,left,right,options.timeToleranceSeconds))
            } else if current == 0 { extrema.append(right) }
            left = right; prior = current
        }
        let points = Array(Set([0.0,window]+extrema)).sorted()
        var values = try points.map(value)
        let tolerance = options.grazingToleranceDegrees
        if abs(values[0]) <= max(tolerance,abs(try slope(0))*options.timeToleranceSeconds) { values[0] = 0 }
        let endTolerance = max(tolerance,abs(try slope(window))*options.timeToleranceSeconds)
        var tangency = (1..<(points.count-1)).contains { abs(values[$0]) <= tolerance }
        var crossings: [(rise: Bool,time: Double)] = []
        for index in 0..<(points.count-1) {
            let left = points[index], right = points[index+1], a = values[index], b = values[index+1]
            if a*b < 0, abs(a) > tolerance, abs(b) > tolerance {
                let root = try eventRoot(value,left,right,options.timeToleranceSeconds)
                crossings.append((b > a,root))
            } else if right == window, abs(b) <= endTolerance {
                let derivative = try slope(right)
                if abs(derivative) <= tolerance { tangency = true }
                else if abs(a) > tolerance { crossings.append((derivative > 0,right)) }
            }
        }
        crossings = crossings.filter { $0.time > options.timeToleranceSeconds }
        var classified = values
        if abs(classified[0]) <= tolerance, !tangency, points.count > 1 {
            classified[0] = try value(points[1]/2.0)
        }
        func result(_ rising: Bool) throws -> EventResult {
            let matches = crossings.filter { $0.rise == rising && $0.time > options.timeToleranceSeconds }
            if let time = matches.map({ $0.time }).min() { return try .event(instant(time)) }
            if tangency { return .noEvent(.tangency) }
            if !crossings.isEmpty { return .noEvent(.oppositeEventOnly) }
            if classified.min()! > tolerance { return .alwaysAbove }
            if classified.max()! < -tolerance { return .alwaysBelow }
            return .noEvent(.tangency)
        }
        return try (result(true),result(false))
    }

    public func nextRise(_ body: Body, after: Instant, at observer: Observer, windowDays: Double = 1,
                         options: EventOptions = EventOptions(), deltaT: (any DeltaTModel)? = nil) throws -> EventResult {
        try searchEvents(body,after: after,observer: observer,windowDays: windowDays,options: options,deltaT: deltaT).0
    }
    public func nextSet(_ body: Body, after: Instant, at observer: Observer, windowDays: Double = 1,
                        options: EventOptions = EventOptions(), deltaT: (any DeltaTModel)? = nil) throws -> EventResult {
        try searchEvents(body,after: after,observer: observer,windowDays: windowDays,options: options,deltaT: deltaT).1
    }
    /// Daily windows of exactly 86400 UT1 seconds, sharing the rise/set search.
    public func riseSetSeries(_ body: Body, start: JulianDate, days: Int, at observer: Observer,
                              options: EventOptions = EventOptions(), deltaT: (any DeltaTModel)? = nil) throws -> [RiseSetDay] {
        try options.validate()
        guard body == .sun || body == .moon else { throw EventError.invalidInput("rise/set supports sun and moon") }
        guard (0...366).contains(days) else { throw EventError.invalidInput("days must be from 0 to 366") }
        let model: any DeltaTModel = try deltaT ?? DefaultDeltaT()
        var history: [[Double]] = []
        return try (0..<days).map { day in
            let instant = try Instant(ut: start.addingSeconds(Double(day)*86400.0),deltaT: model)
            let coefficients: [[Double]] = [[1], [1], [2,-1], [3,-3,1], [4,-6,4,-1], [5,-10,10,-5,1], [6,-15,20,-15,6,-1]]
            let weights = coefficients[history.count]
            let seeds: [Double]? = history.isEmpty ? nil : (0..<2).map { index in
                zip(weights, history.reversed()).reduce(0.0) { $0+$1.0*$1.1[index] }
            }
            let pair = try searchEvents(body,after: instant,observer: observer,windowDays: 1,options: options,deltaT: model,seeds: seeds,allowPrediction: true)
            if case .event(let rise) = pair.0, case .event(let set) = pair.1 {
                history.append([rise,set].map { (Double($0.ut.dayNumber-instant.ut.dayNumber)*86400)+($0.ut.hour-instant.ut.hour)*3600 })
                if history.count > 6 { history.removeFirst() }
            } else { history.removeAll(keepingCapacity: true) }
            return RiseSetDay(start: instant,rise: pair.0,set: pair.1)
        }
    }
}
