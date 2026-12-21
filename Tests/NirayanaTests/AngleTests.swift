// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana
import CERFA

private let angleRoot = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
private func angularDifference(_ a: Double, _ b: Double) -> Double {
    let difference = a-b
    return difference - 360*(difference/360).rounded()
}
private func trueObliquity(_ instant: Instant) -> Double {
    let (a,b) = instant.tt.parts
    var longitude = 0.0, tilt = 0.0
    eraNut06a(a,b,&longitude,&tilt)
    return eraObl06(a,b)+tilt
}

@Test func risingQuadrantsAcrossHemispheres() throws {
    for year in [1850,2000,2145] {
        for month in [3,6,9,12] {
            let instant = try Instant(year: year, month: month, day: 21, deltaT: ConstantDeltaT(64))
            let epsilon = trueObliquity(instant)
            for latitude in [0.0,27.15,-33.9,66.56,-66.56,80,-80,85,-85,89,-89] {
                for theta in stride(from: 0.0, to: 360.0, by: 45) {
                    let longitude = theta - (try instant.siderealTime())*15
                    let value = try instant.angles(latitude: latitude, longitude: longitude)
                    let phi = latitude*Double.pi/180, hour = value.armc*Double.pi/180
                    let a = value.ascendant*Double.pi/180
                    let x = cos(a), y = sin(a)*cos(epsilon), z = sin(a)*sin(epsilon)
                    let altitudeSine = cos(phi)*(cos(hour)*x+sin(hour)*y)+sin(phi)*z
                    let east = -sin(hour)*x+cos(hour)*y
                    #expect(abs(altitudeSine) < 2e-14)
                    #expect(east > 0)
                    let m = value.mc*Double.pi/180
                    let ra = atan2(sin(m)*cos(epsilon),cos(m))*180/Double.pi
                    #expect(abs(angularDifference(ra,value.armc)) < 1e-12)
                    #expect(value.wholeSignCusps[0] == floor(value.ascendant/30)*30)
                    for i in 1..<12 {
                        #expect((value.wholeSignCusps[i]-value.wholeSignCusps[i-1]+360).truncatingRemainder(dividingBy: 360) == 30)
                    }
                }
            }
        }
    }
}

@Test func polarErrorsAndTangencyBranches() throws {
    let instant = try Instant(ut: 2451545, deltaT: ConstantDeltaT(64))
    for pole in [-90.0,90] {
        #expect(throws: AngleError.polarLocation) { try instant.angles(latitude: pole, longitude: 0) }
    }
    #expect(throws: AngleError.self) { try instant.angles(latitude: 91, longitude: 0) }
    #expect(throws: AngleError.self) { try instant.siderealTime(longitude: .infinity) }
    let epsilon = trueObliquity(instant), gast = try instant.siderealTime()*15
    for sign in [-1.0,1] {
        let circle = sign*(90-epsilon*180/Double.pi)
        let theta = sign > 0 ? 270.0 : 90.0
        #expect(throws: AngleError.undefinedAscendant) { try instant.angles(latitude: circle, longitude: theta-gast) }
        let latitude = sign*80
        let tangent = asin(-1/(tan(latitude*Double.pi/180)*tan(epsilon)))*180/Double.pi
        #expect(throws: AngleError.undefinedAscendant) { try instant.angles(latitude: latitude, longitude: tangent-gast) }
        let left = try instant.angles(latitude: latitude, longitude: tangent-gast-0.001)
        let right = try instant.angles(latitude: latitude, longitude: tangent-gast+0.001)
        #expect(abs(angularDifference(left.ascendant,right.ascendant)) > 179.99)
    }
    let value = try instant.angles(latitude: 85, longitude: 180-gast)
    #expect(floor(value.mc/30) == floor(value.ascendant/30))
    #expect(value.wholeSignCusps[9] != value.mc)
}

@Test func siderealTimeScalesAndAngleSeries() throws {
    let ephemeris = try Ephemeris(url: angleRoot.appendingPathComponent("tests/data/de440-test.bsp"))
    let epochs = try (0..<121).map { try Instant(ut: JulianDate(dayNumber: 2451545, hour: Double($0)/60), deltaT: ConstantDeltaT(64)) }
    let definition = try Ayanamsa(.lahiri, anchorMode: .referenceJ2000)
    let zodiac = Zodiac.sidereal(definition)
    let values = try ephemeris.angleSeries(at: epochs, latitude: -85, longitude: 151.2, zodiac: zodiac)
    for (instant,value) in zip(epochs,values) {
        #expect(try instant.angles(latitude: -85, longitude: 151.2, zodiac: zodiac) == value)
        let tropical = try instant.angles(latitude: -85, longitude: 151.2)
        let (first,second) = instant.tt.parts
        var dpsi = 0.0, deps = 0.0
        eraNut06a(first,second,&dpsi,&deps)
        #expect(abs(angularDifference(tropical.ascendant-value.ascendant,definition.degrees(at: instant)+dpsi*(180/Double.pi))) < 1e-12)
        #expect(value.armc == tropical.armc)
        #expect(try ephemeris.siderealTime(at: instant) == instant.siderealTime())
        let (ua,ub) = instant.ut.parts, (ta,tb) = instant.tt.parts
        #expect(abs(try instant.siderealTime(kind: .mean) - eraGmst06(ua,ub,ta,tb)*12/Double.pi) < 1e-13)
        #expect(abs(try instant.siderealTime() - eraGst06a(ua,ub,ta,tb)*12/Double.pi) < 1e-13)
    }
    #expect(try ephemeris.angleSeries(at: [], latitude: 0, longitude: 0).isEmpty)
    let later = try Instant(ut: epochs[0].ut.addingSeconds(0.033), deltaT: ConstantDeltaT(64))
    let difference = try (later.siderealTime()-epochs[0].siderealTime())*3600
    #expect(abs(difference-0.03309035) < 1e-6)
}

private struct OrientationReference: Decodable {
    struct Input: Decodable {
        struct Date: Decodable { let dayNumber: Int; let hour: Double }
        let utJd: Date
        let latitude: Double?
        let longitude: Double
        let kind: SiderealTimeKind?
    }
    struct Convention: Decodable {
        struct Model: Decodable { let seconds: Double }
        let deltaTModel: Model
    }
    struct Expected: Decodable {
        let hours: Double?
        let ascendant: Double?
        let mc: Double?
        let armc: Double?
        let wholeSignCusps: [Double]?
    }
    let fn: String
    let input: Input
    let conventions: Convention
    let expect: Expected
}

@Test func independentHorizonsOrientationKeys() throws {
    let decoder = JSONDecoder()
    decoder.keyDecodingStrategy = .convertFromSnakeCase
    var count = 0
    for file in ["m3-sidereal-horizons.jsonl","m3-angles-horizons.jsonl"] {
        let text = try String(contentsOf: angleRoot.appendingPathComponent("tests/vectors/"+file), encoding: .utf8)
        for line in text.split(separator: "\n") {
            let row = try decoder.decode(OrientationReference.self, from: Data(line.utf8))
            let instant = try Instant(ut: JulianDate(dayNumber: row.input.utJd.dayNumber, hour: row.input.utJd.hour),
                                      deltaT: ConstantDeltaT(row.conventions.deltaTModel.seconds))
            if row.fn == "angles" {
                let latitude = try #require(row.input.latitude)
                let actual = try instant.angles(latitude: latitude, longitude: row.input.longitude)
                #expect(abs(angularDifference(actual.ascendant,try #require(row.expect.ascendant)))*3600 <= 0.5)
                #expect(abs(angularDifference(actual.mc,try #require(row.expect.mc)))*3600 <= 0.5)
                #expect(abs(angularDifference(actual.armc,try #require(row.expect.armc)))*3600 <= 0.5)
                #expect(actual.wholeSignCusps == row.expect.wholeSignCusps)
            } else {
                let expected = try #require(row.expect.hours)
                let actual = try instant.siderealTime(kind: #require(row.input.kind), longitude: row.input.longitude)
                #expect(abs(angularDifference(actual*15,expected*15))*240 <= 0.01)
            }
            count += 1
        }
    }
    #expect(count == 648)
}
