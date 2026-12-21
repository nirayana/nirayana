// SPDX-License-Identifier: MIT
import Foundation

/// Immutable geometric and apparent ephemeris; correction conventions are explicit.
public struct Ephemeris: Sendable {
    public let kernel: SPK
    public let coverage: KernelCoverage

    public init(url: URL) throws {
        kernel = try SPK(url: url)
        coverage = try KernelCoverage(segments: kernel.segments)
    }

    /// Return J2000 Cartesian km and km/s at the instant's TDB date.
    public func state(target: Int, center: Int = 0, at instant: Instant) throws -> StateVector {
        try coverage.require(instant)
        let date = instant.tdb
        let seconds = ((Double(date.dayNumber) - 2451545.0) - 0.5) * 86400.0 + date.hour * 3600.0
        return try kernel.state(target: target, center: center, tdbSeconds: seconds)
    }
}
