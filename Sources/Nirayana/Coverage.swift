// SPDX-License-Identifier: MIT
import Foundation

internal func coverageDateLabel(_ seconds: Double) -> String {
    let value = 2451545.0 + seconds/86400.0
    guard let jd = try? JulianDate(value), let date = try? jd.toCalendar() else { return "\(seconds) TDB seconds" }
    return String(format: "%04d-%02d-%02d %.9fh TDB (JD %.9f)", date.year, date.month, date.day, date.hour, value)
}

public struct CoverageInterval: Sendable, Equatable {
    public let startSeconds: Double
    public let endSeconds: Double
}

public struct KernelCoverage: Sendable {
    public let intervals: [CoverageInterval]
    public static var fullDE440: KernelCoverage {
        KernelCoverage(intervals: [CoverageInterval(startSeconds: -14200747200, endSeconds: 20514081600)])
    }
    private init(intervals: [CoverageInterval]) { self.intervals = intervals }
    internal init(segments: [SPKSegment]) throws {
        var common: [CoverageInterval]?
        let targets = Set(segments.map(\.target)).sorted()
        for target in targets {
            var union: [CoverageInterval] = []
            for segment in segments.filter({ $0.target == target }).sorted(by: { $0.startSeconds < $1.startSeconds }) {
                if let prior = union.last, segment.startSeconds <= prior.endSeconds {
                    union[union.count-1] = CoverageInterval(startSeconds: prior.startSeconds, endSeconds: max(prior.endSeconds, segment.endSeconds))
                } else { union.append(CoverageInterval(startSeconds: segment.startSeconds, endSeconds: segment.endSeconds)) }
            }
            if let before = common {
                common = before.flatMap { a in union.compactMap { b in
                    let low = max(a.startSeconds,b.startSeconds), high = min(a.endSeconds,b.endSeconds)
                    return low <= high ? CoverageInterval(startSeconds: low, endSeconds: high) : nil
                } }
            } else { common = union }
        }
        guard let common, !common.isEmpty else { throw SPKError.invalidFile("kernel has no common coverage across its targets") }
        intervals = common
    }
    public var description: String {
        intervals.map { "\(coverageDateLabel($0.startSeconds)) through \(coverageDateLabel($0.endSeconds))" }.joined(separator: "; ")
    }
    public func require(_ instant: Instant, through end: Instant? = nil) throws {
        func seconds(_ value: Instant) -> Double {
            ((Double(value.tdb.dayNumber)-2451545.0)-0.5)*86400.0 + value.tdb.hour*3600.0
        }
        let first = seconds(instant), last = end.map(seconds) ?? first
        guard intervals.contains(where: { $0.startSeconds <= first && first <= last && last <= $0.endSeconds }) else {
            throw SPKError.kernelCoverage(description)
        }
    }
}
