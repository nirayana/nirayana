// SPDX-License-Identifier: MIT
import Foundation
import CERFA

public enum SiderealTimeKind: String, Sendable, Codable { case mean, apparent }

public enum AngleError: Error, Sendable, Equatable, CustomStringConvertible {
    case invalidInput(String)
    case polarLocation
    case undefinedAscendant
    public var description: String {
        switch self {
        case .invalidInput(let message): return message
        case .polarLocation: return "angles are undefined at latitude +90 or -90 degrees"
        case .undefinedAscendant: return "ecliptic/horizon coincidence or tangency has no unique rising point"
        }
    }
}

/// IAU 2006/2000A quantities at TT, all in degrees; independent of ephemeris coverage.
public struct EarthOrientation: Sendable, Equatable {
    public let meanObliquity: Double
    public let trueObliquity: Double
    public let nutationLongitude: Double
    public let nutationObliquity: Double
}

public struct Angles: Sendable, Equatable, Codable {
    public let ascendant: Double
    public let mc: Double
    public let armc: Double
    public let wholeSignCusps: [Double]
}

private func wrapHours(_ value: Double) -> Double {
    let remainder = value.truncatingRemainder(dividingBy: 24.0)
    return remainder < 0 ? remainder + 24.0 : remainder
}

private func eastLongitude(_ value: Double) throws -> Double {
    guard value.isFinite else { throw AngleError.invalidInput("longitude must be finite") }
    return wrapDegrees(value)
}

private struct Location: Sendable {
    let sine: Double
    let cosine: Double
    let longitude: Double
    init(latitude: Double, longitude: Double) throws {
        guard latitude.isFinite, abs(latitude) <= 90 else {
            throw AngleError.invalidInput("latitude must be finite in [-90,90] degrees")
        }
        self.longitude = try eastLongitude(longitude)
        guard abs(latitude) != 90 else { throw AngleError.polarLocation }
        let radians = latitude * (Double.pi/180.0)
        sine = sin(radians); cosine = cos(radians)
    }
}

private func context(_ instant: Instant) -> (gast: Double, obliquity: Double, longitudeNutation: Double) {
    let (uta, utb) = instant.ut.parts
    let (tta, ttb) = instant.tt.parts
    var gast = 0.0, obliquity = 0.0, longitude = 0.0
    nirayana_sidereal_context(uta, utb, tta, ttb, &gast, &obliquity, &longitude)
    return (gast, obliquity, longitude)
}

private func chartAngles(_ instant: Instant, _ location: Location, _ zodiac: Zodiac) throws -> Angles {
    let orientation = context(instant)
    let hours = wrapHours(orientation.gast * (12.0/Double.pi) + location.longitude/15.0)
    let armc = hours * 15.0, theta = armc * (Double.pi/180.0)
    let sine = sin(theta), cosine = cos(theta)
    let tilt = sin(orientation.obliquity), flat = cos(orientation.obliquity)
    var x = -(flat*location.cosine*sine + tilt*location.sine)
    var y = location.cosine*cosine
    let length = sqrt(x*x + y*y)
    let east = -x*sine + y*flat*cosine
    let tolerance = 64.0 * Double.ulpOfOne
    guard length > tolerance, abs(east) > tolerance*length else { throw AngleError.undefinedAscendant }
    if east < 0 { x = -x; y = -y }
    let degrees = 180.0/Double.pi
    let ascendant = wrapDegrees(atan2(y, x)*degrees)
    let mc = wrapDegrees(atan2(sine, flat*cosine)*degrees)
    var offset = zodiac.degrees(at: instant)
    if zodiac.usesMeanEquinox {
        offset += orientation.longitudeNutation * degrees
    }
    let finalAscendant = wrapDegrees(ascendant-offset), finalMC = wrapDegrees(mc-offset)
    let first = 30.0 * floor(finalAscendant/30.0)
    return Angles(ascendant: finalAscendant, mc: finalMC, armc: armc,
                  wholeSignCusps: (0..<12).map { wrapDegrees(first + 30.0*Double($0)) })
}

extension Instant {
    /// Mean/true obliquity and nutation in longitude/obliquity, in degrees at TT.
    public func earthOrientation() -> EarthOrientation {
        let (first, second) = tt.parts
        var gamma = 0.0, phi = 0.0, psi = 0.0, epsilon = 0.0
        var longitude = 0.0, obliquity = 0.0
        eraPfw06(first, second, &gamma, &phi, &psi, &epsilon)
        eraNut06a(first, second, &longitude, &obliquity)
        let degrees = 180.0/Double.pi
        return EarthOrientation(meanObliquity: epsilon*degrees,
                                trueObliquity: (epsilon+obliquity)*degrees,
                                nutationLongitude: longitude*degrees,
                                nutationObliquity: obliquity*degrees)
    }

    public func siderealTime(kind: SiderealTimeKind = .apparent, longitude: Double = 0) throws -> Double {
        let east = try eastLongitude(longitude)
        let angle: Double
        switch kind {
        case .mean:
            let (uta, utb) = ut.parts, (tta, ttb) = tt.parts
            angle = eraGmst06(uta, utb, tta, ttb)
        case .apparent: angle = context(self).gast
        }
        return wrapHours(angle * (12.0/Double.pi) + east/15.0)
    }

    public func angles(latitude: Double, longitude: Double, zodiac: Zodiac = .tropical) throws -> Angles {
        return try chartAngles(self, Location(latitude: latitude, longitude: longitude), zodiac)
    }
}

extension Ephemeris {
    public func siderealTime(at instant: Instant, kind: SiderealTimeKind = .apparent,
                             longitude: Double = 0) throws -> Double {
        try instant.siderealTime(kind: kind, longitude: longitude)
    }

    public func angles(at instant: Instant, latitude: Double, longitude: Double,
                       zodiac: Zodiac = .tropical) throws -> Angles {
        return try instant.angles(latitude: latitude, longitude: longitude, zodiac: zodiac)
    }

    public func angleSeries(at instants: [Instant], latitude: Double, longitude: Double,
                            zodiac: Zodiac = .tropical) throws -> [Angles] {
        let location = try Location(latitude: latitude, longitude: longitude)
        return try instants.map {
            return try chartAngles($0, location, zodiac)
        }
    }
}
