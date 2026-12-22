// SPDX-License-Identifier: MIT
import Foundation
import CERFA

public enum EclipseError: Error, Sendable, CustomStringConvertible {
    case invalidInput(String)
    case convergence(String)
    public var description: String {
        switch self { case .invalidInput(let message), .convergence(let message): return message }
    }
}
public enum EclipseBody: String, Codable, Sendable { case solar, lunar }
public enum EclipseKind: String, Codable, Sendable { case total, annular, hybrid, partial, penumbral }
public enum ShadowEnlargement: String, Codable, Sendable { case danjon, chauvenet }

public struct EclipseOptions: Sendable {
    public let shadowEnlargement: ShadowEnlargement
    public let sunRadiusKm, earthRadiusKm, earthFlattening: Double
    public let moonRadiusKm, moonUmbralRadiusKm: Double
    public let danjonFactor, chauvenetFactor, lunarMeanRadiusFactor: Double
    public let moonLongitudeOffsetArcsec, moonLatitudeOffsetArcsec: Double
    public let scanStepDays, timeToleranceSeconds: Double
    public init(shadowEnlargement: ShadowEnlargement = .danjon,
                sunRadiusKm: Double = 696000, earthRadiusKm: Double = 6378.137,
                earthFlattening: Double = 1.0/298.257223563,
                moonRadiusKm: Double = 0.2725076*6378.137,
                moonUmbralRadiusKm: Double = 0.2722810*6378.137,
                danjonFactor: Double = 1.01, chauvenetFactor: Double = 1.02,
                lunarMeanRadiusFactor: Double = 0.998340,
                moonLongitudeOffsetArcsec: Double = 0, moonLatitudeOffsetArcsec: Double = 0,
                scanStepDays: Double = 2, timeToleranceSeconds: Double = 0.001) {
        self.shadowEnlargement = shadowEnlargement; self.sunRadiusKm = sunRadiusKm
        self.earthRadiusKm = earthRadiusKm; self.earthFlattening = earthFlattening
        self.moonRadiusKm = moonRadiusKm; self.moonUmbralRadiusKm = moonUmbralRadiusKm
        self.danjonFactor = danjonFactor; self.chauvenetFactor = chauvenetFactor
        self.lunarMeanRadiusFactor = lunarMeanRadiusFactor
        self.moonLongitudeOffsetArcsec = moonLongitudeOffsetArcsec; self.moonLatitudeOffsetArcsec = moonLatitudeOffsetArcsec
        self.scanStepDays = scanStepDays; self.timeToleranceSeconds = timeToleranceSeconds
    }
    internal func validate() throws {
        let numbers = [sunRadiusKm,earthRadiusKm,earthFlattening,moonRadiusKm,moonUmbralRadiusKm,
                       danjonFactor,chauvenetFactor,lunarMeanRadiusFactor,moonLongitudeOffsetArcsec,
                       moonLatitudeOffsetArcsec,scanStepDays,timeToleranceSeconds]
        guard numbers.allSatisfy({ $0.isFinite }), (600000...800000).contains(sunRadiusKm),
              (6000...7000).contains(earthRadiusKm), (0...0.01).contains(earthFlattening),
              (1500...2000).contains(moonRadiusKm), (1500...2000).contains(moonUmbralRadiusKm),
              (1...1.05).contains(danjonFactor), (1...1.05).contains(chauvenetFactor),
              (0.99...1).contains(lunarMeanRadiusFactor), abs(moonLongitudeOffsetArcsec) <= 10,
              abs(moonLatitudeOffsetArcsec) <= 10, (0.25...2).contains(scanStepDays),
              (0.0001...0.01).contains(timeToleranceSeconds) else {
            throw EclipseError.invalidInput("invalid eclipse radii, shadow factors, offsets or search settings; see SPEC")
        }
    }
}

public struct Eclipse: Sendable, Equatable {
    public let body: EclipseBody
    public let kind: EclipseKind
    public let time: Instant
}

private func eclipseSeconds(_ date: JulianDate) -> Double {
    (Double(date.dayNumber)-2451545.0-0.5)*86400.0+date.hour*3600.0
}
private func eclipseDate(_ seconds: Double) throws -> JulianDate {
    let day = floor(seconds/86400.0)
    return try JulianDate(dayNumber: 2451545+Int(day),hour: 12).addingSeconds(seconds-day*86400.0)
}
private func eclipseDot(_ a: [Double], _ b: [Double]) -> Double {
    (a[0]*b[0]+a[1]*b[1])+a[2]*b[2]
}
private func eclipseNorm(_ a: [Double]) -> Double { sqrt(eclipseDot(a,a)) }
private func eclipseSubtract(_ a: [Double], _ b: [Double]) -> [Double] { (0..<3).map { a[$0]-b[$0] } }
private func eclipseUnit(_ a: [Double]) -> [Double] { let n = eclipseNorm(a); return a.map { $0/n } }

private func eclipseRoot(_ function: (Double) throws -> Double, _ low: Double, _ high: Double,
                         _ tolerance: Double) throws -> Double {
    var a = low, b = high
    var fa = try function(a)
    let fb = try function(b)
    if fa == 0 { return a }; if fb == 0 { return b }
    guard fa*fb <= 0 else { throw EclipseError.convergence("extremum is not bracketed") }
    for _ in 0..<80 {
        let c = (a+b)/2.0
        if b-a <= tolerance { return c }
        let fc = try function(c)
        if fc == 0 { return c }
        if fa*fc <= 0 { b = c } else { a = c; fa = fc }
    }
    throw EclipseError.convergence("eclipse refinement did not converge")
}
private func eclipseMinimum(_ function: (Double) throws -> Double, _ low: Double, _ high: Double) throws -> Double {
    let ratio = (sqrt(5.0)-1.0)/2.0
    var a = low, b = high
    var c = b-ratio*(b-a), d = a+ratio*(b-a)
    var fc = try function(c), fd = try function(d)
    for _ in 0..<100 {
        if b-a <= 0.01 { return (a+b)/2.0 }
        if fc < fd {
            b = d; d = c; fd = fc; c = b-ratio*(b-a); fc = try function(c)
        } else {
            a = c; c = d; fc = fd; d = a+ratio*(b-a); fd = try function(d)
        }
    }
    throw EclipseError.convergence("track refinement did not converge")
}

private struct EclipseGeometry {
    let ephemeris: Ephemeris
    let options: EclipseOptions
    let positionOptions = PositionOptions(frame: .equatorial,equinox: .meanOfDate,solarDeflection: false)

    func phase(_ seconds: Double) throws -> (Double,Double) {
        let instant = try Instant(ut: eclipseDate(seconds),deltaT: ConstantDeltaT(0))
        let m = try ephemeris.state(target: 301,center: 399,at: instant).position
        let s = try ephemeris.state(target: 10,center: 399,at: instant).position
        let epsilon = eraObl06(2451545.0,0.0)
        let my = cos(epsilon)*m[1]+sin(epsilon)*m[2], sy = cos(epsilon)*s[1]+sin(epsilon)*s[2]
        return (m[0]*sy-my*s[0],eclipseDot(m,s))
    }
    func vectors(_ seconds: Double) throws -> ([Double],[Double]) {
        let instant = try Instant(ut: eclipseDate(seconds),deltaT: ConstantDeltaT(0))
        let context = try ephemeris.sampleContext([.sun,.moon],instant,positionOptions,.tropical)
        var vectors: [[Double]] = []
        for body in [Body.sun,.moon] {
            let value = try ephemeris.direction(body,context,positionOptions)
            var lon = value[0]*(Double.pi/180.0), lat = value[1]*(Double.pi/180.0)
            var vector = [cos(lat)*cos(lon),cos(lat)*sin(lon),sin(lat)]
            if body == .moon && (options.moonLongitudeOffsetArcsec != 0 || options.moonLatitudeOffsetArcsec != 0) {
                let (first,second) = instant.tt.parts
                let epsilon = eraObl06(first,second), ce = cos(epsilon), se = sin(epsilon)
                var x = vector[0], y = ce*vector[1]+se*vector[2], z = -se*vector[1]+ce*vector[2]
                lon = atan2(y,x)+options.moonLongitudeOffsetArcsec*(Double.pi/648000.0)
                lat = atan2(z,sqrt(x*x+y*y))+options.moonLatitudeOffsetArcsec*(Double.pi/648000.0)
                x = cos(lat)*cos(lon); y = cos(lat)*sin(lon); z = sin(lat)
                vector = [x,ce*y-se*z,se*y+ce*z]
            }
            vectors.append(vector.map { $0*(value[2]*astronomicalUnit) })
        }
        return (vectors[0],vectors[1])
    }
    func shadow(_ seconds: Double, _ body: EclipseBody) throws -> ([Double],[Double],[Double],Double,[Double]) {
        let (sun,moon) = try vectors(seconds)
        let axis = eclipseUnit(body == .solar ? eclipseSubtract(moon,sun) : sun)
        let along = eclipseDot(moon,axis)
        let offset = (0..<3).map { moon[$0]-along*axis[$0] }
        return (sun,moon,axis,along,offset)
    }
    func objective(_ seconds: Double, _ body: EclipseBody) throws -> Double {
        let offset = try shadow(seconds,body).4
        return eclipseDot(offset,offset)
    }
    func ellipsoid(_ seconds: Double) throws -> (Double,Double) {
        let (sun,moon,axis,along,offset) = try shadow(seconds,.solar)
        let o = options, a = options.earthRadiusKm, b = options.earthRadiusKm*(1-options.earthFlattening)
        func q(_ v: [Double], _ w: [Double]) -> Double { (v[0]*w[0]+v[1]*w[1])/(a*a)+v[2]*w[2]/(b*b) }
        let aa = q(axis,axis), bb = q(offset,axis), cc = q(offset,offset)-1.0
        let discriminant = bb*bb-aa*cc
        let near = (-bb-sqrt(max(0.0,discriminant)))/aa
        let path = -along+near
        let separation = eclipseNorm(eclipseSubtract(sun,moon))
        let slope = (o.sunRadiusKm-o.moonUmbralRadiusKm)/separation
        let umbra = (o.moonUmbralRadiusKm-path*slope)/sqrt(1.0-slope*slope)
        return (discriminant,umbra)
    }
    func classify(_ seconds: Double, _ body: EclipseBody) throws -> EclipseKind? {
        let o = options
        let (sun,moon,axis,along,offset) = try shadow(seconds,body)
        let distance = eclipseNorm(offset)
        if body == .lunar {
            let lunarDistance = eclipseNorm(moon), solarDistance = eclipseNorm(sun)
            let pm = asin(o.earthRadiusKm/lunarDistance), ps = asin(o.earthRadiusKm/solarDistance)
            let ss = asin(o.sunRadiusKm/solarDistance)
            let base = o.shadowEnlargement == .danjon ? o.danjonFactor*pm : o.lunarMeanRadiusFactor*pm
            var pen = base+ss+ps, umb = base-ss+ps
            if o.shadowEnlargement == .chauvenet { pen *= o.chauvenetFactor; umb *= o.chauvenetFactor }
            let angular = asin(distance/lunarDistance), limb = asin(o.moonRadiusKm/lunarDistance)
            if angular > pen+limb { return nil }
            if angular > umb+limb { return .penumbral }
            return angular <= umb-limb ? .total : .partial
        }
        let a = o.earthRadiusKm, b = o.earthRadiusKm*(1-o.earthFlattening)
        let polarProjection = sqrt(max(0.0,1.0-axis[2]*axis[2]))
        let cosine = distance != 0 && polarProjection != 0 ? offset[2]/(distance*polarProjection) : 0.0
        let minor = sqrt(a*a*axis[2]*axis[2]+b*b*polarProjection*polarProjection)
        let radius = 1.0/sqrt((1.0-cosine*cosine)/(a*a)+cosine*cosine/(minor*minor))
        let separation = eclipseNorm(eclipseSubtract(sun,moon))
        let penSlope = (o.sunRadiusKm+o.moonRadiusKm)/separation
        let pen = (o.moonRadiusKm-along*penSlope)/sqrt(1.0-penSlope*penSlope)
        if distance > radius+pen { return nil }
        let (disc,umbra) = try ellipsoid(seconds)
        if disc < 0 {
            return distance <= radius+abs(umbra) ? (umbra >= 0 ? .total : .annular) : .partial
        }
        if abs(umbra) > 100.0 { return umbra > 0 ? .total : .annular }
        let contact: (Double) throws -> Double = { try ellipsoid($0).0 }
        let begin = try eclipseRoot(contact,seconds-21600.0,seconds,0.001)
        let end = try eclipseRoot(contact,seconds,seconds+21600.0,0.001)
        var values = try [ellipsoid(begin).1,ellipsoid(end).1]
        for sign in [-1.0,1.0] {
            let f: (Double) throws -> Double = { try sign*ellipsoid($0).1 }
            let grid = (0...8).map { begin+(end-begin)*Double($0)/8.0 }
            let samples = try grid.map(f)
            values.append(contentsOf: samples.map { sign*$0 })
            for i in 1..<8 where samples[i] <= samples[i-1] && samples[i] <= samples[i+1] {
                values.append(try sign*f(eclipseMinimum(f,grid[i-1],grid[i+1])))
            }
        }
        if values.min()! < 0 && values.max()! > 0 { return .hybrid }
        return values.max()! >= 0 ? .total : .annular
    }
}

extension Ephemeris {
    /// Ordered global eclipses in (start,end]; all comparisons and geometry use TT.
    public func eclipses(from start: Instant, through end: Instant, body: EclipseBody? = nil,
                         options: EclipseOptions = EclipseOptions(), deltaT: (any DeltaTModel)? = nil) throws -> [Eclipse] {
        try options.validate()
        let first = eclipseSeconds(start.tt), last = eclipseSeconds(end.tt)
        guard last >= first else { throw EclipseError.invalidInput("end must not precede start") }
        try coverage.require(start,through: end)
        if first == last { return [] }
        let model: any DeltaTModel = try deltaT ?? DefaultDeltaT()
        let geometry = EclipseGeometry(ephemeris: self,options: options)
        let step = options.scanStepDays*86400.0
        let support = coverage.intervals.first { $0.startSeconds <= eclipseSeconds(start.tdb) && eclipseSeconds(end.tdb) <= $0.endSeconds }!
        let low = max(floor((first-2*86400)/step)*step,support.startSeconds+1000.0)
        let high = min(ceil((last+2*86400)/step)*step,support.endSeconds-1000.0)
        guard low <= first && high >= last else { throw SPKError.kernelCoverage("eclipse search requires a 1000-second margin inside kernel coverage; \(coverage.description)") }
        var results: [Eclipse] = []
        var a = low, fa = try geometry.phase(low).0
        while a < high {
            let index = floor(a/step), next = (index+1)*step
            // A multiple of the step can divide to just below its index; skip on, or the scan never advances.
            let b = min(next > a ? next : (index+2)*step,high)
            let fb = try geometry.phase(b).0
            if fa*fb < 0 || fa == 0 {
                let center = try eclipseRoot({ try geometry.phase($0).0 },a,b,60.0)
                let kind: EclipseBody = try geometry.phase(center).1 > 0 ? .solar : .lunar
                if body == nil || body == kind {
                    if try geometry.objective(center,kind) < 20000.0*20000.0 {
                        let derivative: (Double) throws -> Double = { t in
                            try geometry.objective(t+10.0,kind)-geometry.objective(t-10.0,kind)
                        }
                        var peak = try eclipseRoot(derivative,max(support.startSeconds+1010.0,a-86400),
                                                   min(support.endSeconds-1010.0,b+86400),options.timeToleranceSeconds)
                        peak = floor(peak*100.0+0.5)/100.0
                        let date = try eclipseDate(peak)
                        if (start.tt.dayNumber,start.tt.hour) < (date.dayNumber,date.hour)
                            && (date.dayNumber,date.hour) <= (end.tt.dayNumber,end.tt.hour),
                           let classification = try geometry.classify(peak,kind) {
                            results.append(Eclipse(body: kind,kind: classification,time: try Instant(tt: date,deltaT: model)))
                        }
                    }
                }
            }
            a = b; fa = fb
        }
        return results
    }
    /// First solar eclipse in the requested window; longer windows are allowed within kernel coverage.
    public func nextSolarEclipse(after: Instant, windowDays: Double = 370,
                                 options: EclipseOptions = EclipseOptions(), deltaT: (any DeltaTModel)? = nil) throws -> Eclipse? {
        try nextEclipse(after: after,body: .solar,windowDays: windowDays,options: options,deltaT: deltaT)
    }
    /// First lunar eclipse in the requested window; longer windows are allowed within kernel coverage.
    public func nextLunarEclipse(after: Instant, windowDays: Double = 370,
                                 options: EclipseOptions = EclipseOptions(), deltaT: (any DeltaTModel)? = nil) throws -> Eclipse? {
        try nextEclipse(after: after,body: .lunar,windowDays: windowDays,options: options,deltaT: deltaT)
    }
    private func nextEclipse(after: Instant, body: EclipseBody, windowDays: Double,
                             options: EclipseOptions, deltaT: (any DeltaTModel)?) throws -> Eclipse? {
        guard windowDays.isFinite && windowDays > 0 && (windowDays*86400).isFinite else {
            throw EclipseError.invalidInput("windowDays must be positive and finite with a finite duration")
        }
        let model: any DeltaTModel = try deltaT ?? ConstantDeltaT(after.deltaTSeconds)
        let end = try Instant(ut: after.ut.addingSeconds(windowDays*86400.0),deltaT: model)
        return try eclipses(from: after,through: end,body: body,options: options,deltaT: model).first
    }
}
