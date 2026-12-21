// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana

private struct M3Key: Decodable {
    struct Input: Decodable {
        struct Definition: Decodable { let ayanamsa: AyanamsaName; let anchorMode: AyanamsaAnchorMode }
        let utJd: Double
        let latitude: Double?
        let longitude: Double?
        let kind: SiderealTimeKind?
        let body: Body?
        let zodiac: Definition?
    }
    struct Conventions: Decodable {
        struct Model: Decodable { let seconds: Double }
        let deltaTModel: Model
    }
    struct Expected: Decodable {
        let hours: Double?
        let ascendant: Double?
        let mc: Double?
        let armc: Double?
        let wholeSignCusps: [Double]?
        let error: String?
        let longitude: Double?
        let latitude: Double?
    }
    let id: String
    let fn: String
    let input: Input
    let conventions: Conventions
    let expect: Expected
}

private func separation(_ a: Double, _ b: Double, turn: Double = 360) -> Double {
    let delta = a-b
    return abs(delta - turn*(delta/turn).rounded())
}

@Test(.disabled("Comparison vectors are held outside this release"))
func externalSiderealConventions() throws {
    let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    let full = ProcessInfo.processInfo.environment["NIRAYANA_DE440"]
    let ephemeris = try Ephemeris(url: full.map { URL(fileURLWithPath: $0) } ?? root.appendingPathComponent("tests/data/de440-test.bsp"))
    let decoder = JSONDecoder()
    decoder.keyDecodingStrategy = .convertFromSnakeCase
    var count = 0, positionCount = 0
    for name in ["m3-angles-reference", "m3-sidereal-time-reference", "m3-sidereal-positions-reference", "m4-ayanamsas-reference"] {
        let text = try String(contentsOf: root.appendingPathComponent("tests/vectors/\(name).jsonl"), encoding: .utf8)
        for line in text.split(separator: "\n") {
            let row = try decoder.decode(M3Key.self, from: Data(line.utf8))
            let instant = try Instant(ut: row.input.utJd, deltaT: ConstantDeltaT(row.conventions.deltaTModel.seconds))
            let zodiac: Zodiac = try row.input.zodiac.map { .sidereal(try Ayanamsa($0.ayanamsa, anchorMode: $0.anchorMode)) } ?? .tropical
            count += 1
            if row.fn == "sidereal_time" {
                let hours = try instant.siderealTime(kind: #require(row.input.kind), longitude: row.input.longitude ?? 0)
                #expect(separation(hours, try #require(row.expect.hours), turn: 24)*3600 <= 0.01)
            } else if row.fn == "angles" {
                let latitude = try #require(row.input.latitude), longitude = try #require(row.input.longitude)
                if row.id == "angles-error-longitude" {
                    #expect(longitude == 400 && row.expect.error == "invalid_input")
                    #expect(try instant.angles(latitude: latitude, longitude: 400) == instant.angles(latitude: latitude, longitude: 40))
                } else if let error = row.expect.error {
                    if error == "polar_location" {
                        #expect(throws: AngleError.polarLocation) { try instant.angles(latitude: latitude, longitude: longitude) }
                    } else {
                        #expect(error == "invalid_input")
                        #expect(throws: AngleError.self) { try instant.angles(latitude: latitude, longitude: longitude) }
                    }
                } else {
                    let result = try instant.angles(latitude: latitude, longitude: longitude, zodiac: zodiac)
                    #expect(separation(result.ascendant, try #require(row.expect.ascendant))*3600 <= 0.5, "\(row.id)")
                    #expect(separation(result.mc, try #require(row.expect.mc))*3600 <= 0.5)
                    #expect(separation(result.armc, try #require(row.expect.armc))*3600 <= 0.5)
                    if let cusps = row.expect.wholeSignCusps { #expect(result.wholeSignCusps == cusps) }
                }
            } else {
                #expect(row.fn == "position")
                let year = try instant.ut.toCalendar().year
                if full == nil && !(1990..<2030).contains(year) { continue }
                let body = try #require(row.input.body)
                let value = try ephemeris.position(body, at: instant, zodiac: zodiac)
                let tolerance = body == .meanNode ? 0.5 : (body == .trueNode ? 1.0 : 0.05)
                #expect(separation(value.longitude, try #require(row.expect.longitude))*3600 <= tolerance, "\(row.id)")
                #expect(abs(value.latitude - (try #require(row.expect.latitude)))*3600 <= 0.05)
                positionCount += 1
            }
        }
    }
    #expect(count == 1496)
    #expect(positionCount > 0)
    if full != nil { #expect(positionCount == 480) }
}
