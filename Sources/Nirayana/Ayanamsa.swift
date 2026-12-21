// SPDX-License-Identifier: MIT
import Foundation
import CERFA

public enum PositionError: Error, Sendable, CustomStringConvertible {
    case invalidConvention(String)
    case undefinedDirection
    case convergence
    public var description: String {
        switch self {
        case .invalidConvention(let message): return message
        case .undefinedDirection: return "direction is undefined for zero or non-finite range"
        case .convergence: return "light-time iteration did not converge; increase iteration limit"
        }
    }
}

public enum AyanamsaName: String, Sendable, Codable, CaseIterable {
    case tropical, lahiri, krishnamurti, raman, yukteshwar
    case faganBradley = "fagan_bradley"
}

public enum AyanamsaAnchorMode: String, Sendable, Codable {
    case explicit
    case referenceJ2000 = "reference_j2000"
}

public struct Ayanamsa: Sendable {
    public let name: AyanamsaName
    public let epoch: JulianDate?
    public let epochDegrees: Double?
    public let includeNutation: Bool
    public let anchorMode: AyanamsaAnchorMode

    public init(_ name: AyanamsaName, epoch: JulianDate? = nil,
                epochDegrees: Double? = nil, includeNutation: Bool = false,
                anchorMode: AyanamsaAnchorMode = .explicit) throws {
        var resolvedEpoch = epoch, resolvedDegrees = epochDegrees
        if anchorMode == .referenceJ2000 {
            guard name != .tropical, epoch == nil, epochDegrees == nil else {
                throw PositionError.invalidConvention("reference_j2000 requires a non-tropical name and no explicit anchor")
            }
            // Exact maintainer-supplied fits; see docs/AYANAMSA-ANCHORS.md.
            switch name {
            case .lahiri: resolvedDegrees = 23.8570923254552
            case .krishnamurti: resolvedDegrees = 23.760240012072813
            case .raman: resolvedDegrees = 22.41079101207282
            case .faganBradley: resolvedDegrees = 24.740299966181283
            case .yukteshwar: resolvedDegrees = 22.47880299955449
            case .tropical: throw PositionError.invalidConvention("tropical has no fitted anchor")
            }
            resolvedEpoch = try JulianDate(2451545.0)
        }
        if name == .tropical {
            guard epoch == nil, epochDegrees == nil, !includeNutation else {
                throw PositionError.invalidConvention("tropical is exactly zero and accepts no anchor or nutation")
            }
        } else {
            guard resolvedEpoch != nil, let value = resolvedDegrees, value.isFinite else {
                throw PositionError.invalidConvention("\(name.rawValue) requires explicit TT epoch and finite mean epochDegrees; historical anchor is open")
            }
        }
        self.name = name
        self.epoch = resolvedEpoch
        self.epochDegrees = resolvedDegrees
        self.includeNutation = includeNutation
        self.anchorMode = anchorMode
    }

    public var provenance: String {
        if anchorMode == .referenceJ2000 {
            return "fitted to a reference implementation at J2000, not published"
        }
        return name == .tropical ? "zero by definition" : "caller-supplied explicit anchor"
    }

    public func degrees(at instant: Instant) -> Double {
        guard name != .tropical, let epoch, let epochDegrees else { return 0.0 }
        let (first, second) = instant.tt.parts
        let (epochFirst, epochSecond) = epoch.parts
        let before = nirayana_precession(epochFirst, epochSecond)
        let after = nirayana_precession(first, second)
        var value = epochDegrees + (after - before) * (180.0 / Double.pi)
        if includeNutation {
            var longitude = 0.0, obliquity = 0.0
            eraNut06a(first, second, &longitude, &obliquity)
            value += longitude * (180.0 / Double.pi)
        }
        return wrapDegrees(value)
    }
}

public enum SiderealConvention: String, Sendable, Codable, CaseIterable {
    case meanEquinox = "mean_equinox"
    case apparent
}

public enum Zodiac: Sendable {
    case tropical
    case sidereal(Ayanamsa, convention: SiderealConvention = .meanEquinox)

    var usesMeanEquinox: Bool {
        if case .sidereal(let definition, .meanEquinox) = self { return definition.name != .tropical }
        return false
    }

    func degrees(at instant: Instant) -> Double {
        switch self {
        case .tropical: return 0.0
        case .sidereal(let definition, _): return definition.degrees(at: instant)
        }
    }
}

internal func wrapDegrees(_ value: Double) -> Double {
    let remainder = value.truncatingRemainder(dividingBy: 360.0)
    return remainder < 0 ? remainder + 360.0 : remainder
}
