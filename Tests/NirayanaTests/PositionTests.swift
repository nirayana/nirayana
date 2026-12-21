// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana

private let projectRoot = URL(fileURLWithPath: #filePath)
    .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()

private struct PositionReference: Decodable {
    let id: String
    let fn: String
    let input: Input
    let expect: [String: Double]
    let conventions: Conventions
    struct SplitDate: Decodable { let dayNumber: Int; let hour: Double }
    struct Input: Decodable { let body: Body; let utJd: SplitDate }
    struct Model: Decodable { let kind: String; let seconds: Double }
    struct Conventions: Decodable {
        let origin: PositionOrigin
        let frame: PositionFrame
        let equinox: PositionEquinox
        let lightTime: Bool
        let solarDeflection: Bool
        let aberration: Bool
        let precessionNutation: Bool
        let planetReference: PlanetReference
        let deltaTModel: Model
        let absoluteTolerances: [String: Double]
    }
}

private func validatePositions(kernel: URL, vectors: URL) throws {
    let ephemeris = try Ephemeris(url: kernel)
    let decoder = JSONDecoder()
    decoder.keyDecodingStrategy = .convertFromSnakeCase
    let text = try String(contentsOf: vectors, encoding: .utf8)
    var maxima = [Double](repeating: 0.0, count: 6)
    var count = 0
    for line in text.split(separator: "\n") {
        let row = try decoder.decode(PositionReference.self, from: Data(line.utf8))
        #expect(row.fn == "position")
        let c = row.conventions
        #expect(c.deltaTModel.kind == "constant")
        let instant = try Instant(ut: JulianDate(dayNumber: row.input.utJd.dayNumber, hour: row.input.utJd.hour),
                                  deltaT: ConstantDeltaT(c.deltaTModel.seconds))
        let result = try ephemeris.position(row.input.body, at: instant,
            options: PositionOptions(origin: c.origin, frame: c.frame, equinox: c.equinox,
                lightTime: c.lightTime, solarDeflection: c.solarDeflection, aberration: c.aberration,
                precessionNutation: c.precessionNutation, planetReference: c.planetReference))
        let year = try instant.ut.decimalYear()
        let angular = (year >= 1900 && year < 2101 ? 0.05 : 0.5)/3600.0
        let actual = [result.longitude, result.latitude, result.distance,
                      result.longitudeSpeed, result.latitudeSpeed, result.distanceSpeed]
        let names = ["longitude", "latitude", "distance", "longitude_speed", "latitude_speed", "distance_speed"]
        for index in 0..<6 {
            let name = names[index]
            let expected = try #require(row.expect[name])
            var error = actual[index] - expected
            if index == 0 { error -= 360.0 * (error/360.0).rounded() }
            let fallback = index < 2 ? angular : (index == 3 ? 1e-5 : 0)
            let tolerance = c.absoluteTolerances[name] ?? fallback
            maxima[index] = max(maxima[index], abs(error))
            #expect(abs(error) <= tolerance, "\(row.id) \(name) error \(error)")
        }
        count += 1
    }
    #expect(count > 0)
    print("Swift JPL apparent keys: \(count) rows; maximum errors \(maxima)")
}

@Test func independentApparentPositions() throws {
    try validatePositions(kernel: projectRoot.appendingPathComponent("tests/data/de440-test.bsp"),
                          vectors: projectRoot.appendingPathComponent("tests/vectors/positions-horizons.jsonl"))
}

@Test func independentFullRangeApparentPositions() throws {
    guard let path = ProcessInfo.processInfo.environment["NIRAYANA_DE440"] else {
        print("Full-range apparent position keys skipped: NIRAYANA_DE440 not configured")
        return
    }
    try validatePositions(kernel: URL(fileURLWithPath: path),
                          vectors: projectRoot.appendingPathComponent("tests/vectors/positions-horizons-full.jsonl"))
}

@Test func positionConventionsAndNodes() throws {
    let ephemeris = try Ephemeris(url: projectRoot.appendingPathComponent("tests/data/de440-test.bsp"))
    let instant = try Instant(ut: 2451545.0, deltaT: ConstantDeltaT(64))
    let standard = try ephemeris.position(.mercury, at: instant)
    for options in [PositionOptions(lightTime: false), PositionOptions(solarDeflection: false),
                    PositionOptions(aberration: false), PositionOptions(precessionNutation: false)] {
        let result = try ephemeris.position(.mercury, at: instant, options: options)
        #expect(result.longitude != standard.longitude)
    }
    #expect(throws: (any Error).self) {
        try ephemeris.position(.mars, at: instant, options: PositionOptions(planetReference: .center))
    }
    #expect(throws: PositionError.self) {
        try ephemeris.position(.moon, at: instant, options: PositionOptions(lightTimeMaxIterations: 1))
    }
    #expect(throws: PositionError.self) {
        try ephemeris.position(.moon, at: instant, options: PositionOptions(speedStepSeconds: 0))
    }
    let sun = try ephemeris.position(.sun, at: instant, options: PositionOptions(origin: .heliocentric))
    #expect(sun.longitude == 0 && sun.distance == 0 && sun.longitudeSpeed == 0)
    for body in [Body.meanNode, .trueNode] {
        let node = try ephemeris.position(body, at: instant)
        let geometric = try ephemeris.position(body, at: instant,
            options: PositionOptions(lightTime: false, solarDeflection: false, aberration: false))
        #expect(node == geometric)
        #expect(node.latitude == 0 && node.distance == 0 && node.distanceSpeed == 0)
        #expect(throws: PositionError.self) {
            try ephemeris.position(body, at: instant, options: PositionOptions(origin: .heliocentric))
        }
    }
}

private struct SolarOriginReference: Decodable {
    let id: String
    let input: PositionReference.Input
    let expect: [String: Double]
    struct Conventions: Decodable { let deltaTModel: PositionReference.Model }
    let conventions: Conventions
}

@Test func independentSolarOriginClosure() throws {
    let full = ProcessInfo.processInfo.environment["NIRAYANA_DE440"]
    let kernel = full.map { URL(fileURLWithPath: $0) } ?? projectRoot.appendingPathComponent("tests/data/de440-test.bsp")
    let ephemeris = try Ephemeris(url: kernel)
    let decoder = JSONDecoder()
    decoder.keyDecodingStrategy = .convertFromSnakeCase
    let text = try String(contentsOf: projectRoot.appendingPathComponent("tests/vectors/m3-heliocentric-horizons.jsonl"), encoding: .utf8)
    var count = 0
    for line in text.split(separator: "\n") {
        let row = try decoder.decode(SolarOriginReference.self, from: Data(line.utf8))
        let date = try JulianDate(dayNumber: row.input.utJd.dayNumber, hour: row.input.utJd.hour)
        let year = try date.toCalendar().year
        if full == nil && !(1990...2030).contains(year) { continue }
        let instant = try Instant(ut: date, deltaT: ConstantDeltaT(row.conventions.deltaTModel.seconds))
        let value = try ephemeris.position(row.input.body, at: instant, options: PositionOptions(origin: .heliocentric))
        let longitude = value.longitude - (try #require(row.expect["longitude"]))
        let circular = longitude - 360*(longitude/360).rounded()
        #expect(abs(circular)*3600 < 0.05, "\(row.id)")
        #expect(abs(value.latitude - (try #require(row.expect["latitude"])))*3600 < 0.05)
        #expect(abs(value.distance - (try #require(row.expect["distance"]))) < 1e-7)
        count += 1
    }
    #expect(count == (full == nil ? 6 : 18))
}

@Test func ayanamsaAnchorAndSiderealOutput() throws {
    let ephemeris = try Ephemeris(url: projectRoot.appendingPathComponent("tests/data/de440-test.bsp"))
    let epoch = try JulianDate(2451545.0)
    let instant = try Instant(ut: epoch, deltaT: ConstantDeltaT(0))
    for name in AyanamsaName.allCases where name != .tropical {
        #expect(throws: PositionError.self) { try Ayanamsa(name) }
        let definition = try Ayanamsa(name, epoch: epoch, epochDegrees: 23.0)
        #expect(definition.degrees(at: instant) == 23.0)
        let tropical = try ephemeris.position(.moon, at: instant)
        let sidereal = try ephemeris.position(.moon, at: instant, zodiac: .sidereal(definition, convention: .apparent))
        #expect(abs(tropical.longitude - sidereal.longitude - 23.0) < 1e-13)
        #expect(tropical.latitude == sidereal.latitude && tropical.distance == sidereal.distance)
    }
    #expect(try Ayanamsa(.tropical).degrees(at: instant) == 0)
}

@Test func batchPositionsAndSeries() throws {
    let ephemeris = try Ephemeris(url: projectRoot.appendingPathComponent("tests/data/de440-test.bsp"))
    let instant = try Instant(ut: 2451545.0, deltaT: ConstantDeltaT(64))
    let other = try Instant(ut: 2451544.9, deltaT: ConstantDeltaT(-1))
    let definition = try Ayanamsa(.lahiri, epoch: JulianDate(2451545), epochDegrees: 23, includeNutation: true)
    let zodiac = Zodiac.sidereal(definition)
    for options in [PositionOptions(), PositionOptions(origin: .heliocentric), PositionOptions(frame: .equatorial),
                    PositionOptions(equinox: .meanOfDate), PositionOptions(lightTime: false),
                    PositionOptions(solarDeflection: false), PositionOptions(aberration: false),
                    PositionOptions(precessionNutation: false), PositionOptions(speedStepSeconds: 3600)] {
        let bodies = Body.allCases.filter { options.origin == .geocentric || ($0 != .meanNode && $0 != .trueNode) } + [.moon]
        let expected = try bodies.map { try ephemeris.position($0, at: instant, zodiac: zodiac, options: options) }
        #expect(try ephemeris.positions(bodies, at: instant, zodiac: zodiac, options: options) == expected)
        let epochs = [instant, other, instant]
        let series = try epochs.map { try ephemeris.position(.mercury, at: $0, zodiac: zodiac, options: options) }
        #expect(try ephemeris.positionSeries(.mercury, at: epochs, zodiac: zodiac, options: options) == series)
    }
    #expect(try ephemeris.positions([], at: instant).isEmpty)
    #expect(try ephemeris.positionSeries(.moon, at: []).isEmpty)
    #expect(throws: PositionError.self) {
        try ephemeris.positions([.moon, .meanNode], at: instant, options: PositionOptions(origin: .heliocentric))
    }
    #expect(throws: PositionError.self) {
        try ephemeris.positions([], at: instant, options: PositionOptions(speedStepSeconds: 0))
    }
}

private struct AyanamsaReference: Decodable {
    struct Input: Decodable {
        let name: AyanamsaName
        let utJd: Double
        let epochJd: Double
        let epochDegrees: Double
    }
    struct Conventions: Decodable {
        struct Model: Decodable { let seconds: Double }
        let deltaTModel: Model
        let includeNutation: Bool
        let absoluteToleranceArcsec: Double
    }
    struct Expected: Decodable { let degrees: Double }
    let input: Input
    let conventions: Conventions
    let expect: Expected
}

@Test(.disabled("Comparison vectors are held outside this release"))
func fittedAyanamsaReferenceKeys() throws {
    let path = projectRoot.appendingPathComponent("tests/vectors/m2-ayanamsa-reference.jsonl")
    let text = try String(contentsOf: path, encoding: .utf8)
    let decoder = JSONDecoder()
    decoder.keyDecodingStrategy = .convertFromSnakeCase
    var maximum = 0.0, count = 0
    for line in text.split(separator: "\n") {
        let row = try decoder.decode(AyanamsaReference.self, from: Data(line.utf8))
        let instant = try Instant(ut: row.input.utJd, deltaT: ConstantDeltaT(row.conventions.deltaTModel.seconds))
        let definition = try Ayanamsa(row.input.name, includeNutation: row.conventions.includeNutation, anchorMode: .referenceJ2000)
        #expect(definition.provenance == "fitted to a reference implementation at J2000, not published")
        #expect(definition.anchorMode == .referenceJ2000)
        #expect(definition.epochDegrees?.bitPattern == row.input.epochDegrees.bitPattern)
        #expect(definition.epoch?.value == row.input.epochJd)
        let value = definition.degrees(at: instant)
        let error = abs((value - row.expect.degrees + 180).truncatingRemainder(dividingBy: 360) - 180)*3600
        maximum = max(maximum, error)
        #expect(error <= row.conventions.absoluteToleranceArcsec)
        for nutation in [false, true] {
            let fitted = try Ayanamsa(row.input.name, includeNutation: nutation, anchorMode: .referenceJ2000)
            let explicit = try Ayanamsa(row.input.name, epoch: JulianDate(row.input.epochJd),
                                       epochDegrees: row.input.epochDegrees, includeNutation: nutation)
            #expect(fitted.degrees(at: instant) == explicit.degrees(at: instant))
        }
        count += 1
    }
    #expect(count == 230)
    #expect(maximum < 0.00101)
    print("Swift fitted ayanamsa keys: \(count) rows; maximum \(maximum) arcsec")
}

@Test func fittedAyanamsaSelectionAndSiderealOutput() throws {
    for name in AyanamsaName.allCases where name != .tropical {
        let definition = try Ayanamsa(name, anchorMode: .referenceJ2000)
        let epoch = try Instant(ut: 2451545.0, deltaT: ConstantDeltaT(0))
        #expect(definition.degrees(at: epoch) == definition.epochDegrees)
        #expect(throws: PositionError.self) { try Ayanamsa(name) }
        #expect(throws: PositionError.self) {
            try Ayanamsa(name, epoch: JulianDate(2451545), anchorMode: .referenceJ2000)
        }
        #expect(throws: PositionError.self) {
            try Ayanamsa(name, epochDegrees: 23, anchorMode: .referenceJ2000)
        }
    }
    #expect(throws: PositionError.self) { try Ayanamsa(.tropical, anchorMode: .referenceJ2000) }
    let ephemeris = try Ephemeris(url: projectRoot.appendingPathComponent("tests/data/de440-test.bsp"))
    let instant = try Instant(ut: 2451545.0, deltaT: ConstantDeltaT(64))
    let definition = try Ayanamsa(.lahiri, anchorMode: .referenceJ2000)
    let explicit = try Ayanamsa(.lahiri, epoch: definition.epoch, epochDegrees: definition.epochDegrees)
    #expect(try ephemeris.position(.moon, at: instant, zodiac: .sidereal(definition)) ==
            ephemeris.position(.moon, at: instant, zodiac: .sidereal(explicit)))
}
