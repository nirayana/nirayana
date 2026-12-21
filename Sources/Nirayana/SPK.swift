// SPDX-License-Identifier: MIT
import Foundation

public enum SPKError: Error, Sendable, CustomStringConvertible {
    case invalidFile(String)
    case unsupportedFormat(String)
    case unsupportedType(Int)
    case unsupportedFrame(Int)
    case invalidTime
    case coverage(target: Int, seconds: Double, start: Double, end: Double)
    case kernelCoverage(String)
    case missingPath(target: Int, center: Int, seconds: Double)
    case cycle(Int)
    case io(String)

    public var description: String {
        switch self {
        case .invalidFile(let detail): return "Invalid SPK: \(detail)"
        case .unsupportedFormat(let detail): return "Unsupported SPK format: \(detail)"
        case .unsupportedType(let kind): return "SPK type \(kind) is unsupported; use type 2 or 3"
        case .unsupportedFrame(let frame): return "SPK frame \(frame) is unsupported; use J2000 frame 1"
        case .invalidTime: return "TDB seconds must be finite"
        case .coverage(let target, let seconds, let start, let end):
            return "No coverage for target \(target) at \(seconds); supported range \(coverageDateLabel(start)) through \(coverageDateLabel(end))"
        case .kernelCoverage(let range): return "Request outside kernel coverage; supported range: \(range); no analytic fallback"
        case .missingPath(let target, let center, let seconds):
            return "No SPK path from target \(target) to center \(center) at \(seconds)"
        case .cycle(let body): return "Cycle in SPK body chain at target \(body)"
        case .io(let detail): return "Cannot read SPK file: \(detail)"
        }
    }
}

/// Cartesian position in km and velocity in km/s, in J2000 axes.
public struct StateVector: Sendable, Equatable {
    public let position: [Double]
    public let velocity: [Double]

    internal init(position: [Double], velocity: [Double]) {
        self.position = position
        self.velocity = velocity
    }

    internal static var zero: StateVector {
        StateVector(position: [0, 0, 0], velocity: [0, 0, 0])
    }

    internal static func + (lhs: StateVector, rhs: StateVector) -> StateVector {
        StateVector(position: (0..<3).map { lhs.position[$0] + rhs.position[$0] },
                    velocity: (0..<3).map { lhs.velocity[$0] + rhs.velocity[$0] })
    }

    internal static func - (lhs: StateVector, rhs: StateVector) -> StateVector {
        StateVector(position: (0..<3).map { lhs.position[$0] - rhs.position[$0] },
                    velocity: (0..<3).map { lhs.velocity[$0] - rhs.velocity[$0] })
    }
}

public struct SPKSegment: Sendable, Equatable {
    public let startSeconds: Double
    public let endSeconds: Double
    public let target: Int
    public let center: Int
    public let frame: Int
    public let dataType: Int
    public let firstAddress: Int
    public let lastAddress: Int
    public let initialEpoch: Double
    public let intervalLength: Double
    public let recordSize: Int
    public let recordCount: Int
    public let name: String
}

/// An immutable snapshot of one SPK, with no shared mutable evaluation cache.
public struct SPK: Sendable {
    private let data: Data
    private let littleEndian: Bool
    public let segments: [SPKSegment]
    private let segmentsByTarget: [Int: [SPKSegment]]

    /// Bytes retained in the immutable, copied coefficient store (not mapped).
    public var storageByteCount: Int { data.count }

    public init(url: URL) throws {
        let snapshot: Data
        do { snapshot = try Data(contentsOf: url) }
        catch { throw SPKError.io(error.localizedDescription) }
        try self.init(data: snapshot)
    }

    public init(data input: Data) throws {
        // Force a copy so externally managed Data storage cannot change this value.
        let data = input.withUnsafeBytes { Data($0) }
        guard data.count >= 3072, data.count % 1024 == 0 else {
            throw SPKError.invalidFile("truncated input; expected complete 1024-byte DAF records")
        }
        guard Array(data[0..<8]) == Array("DAF/SPK ".utf8) else {
            throw SPKError.invalidFile("expected a DAF/SPK file identification record")
        }
        let formatID = String(decoding: data[88..<96], as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines)
        guard formatID == "LTL-IEEE" || formatID == "BIG-IEEE" else {
            throw SPKError.unsupportedFormat("use LTL-IEEE or BIG-IEEE")
        }
        let little = formatID == "LTL-IEEE"
        let reader = BinaryReader(data: data, littleEndian: little)
        guard reader.integer(at: 8) == 2, reader.integer(at: 12) == 6 else {
            throw SPKError.invalidFile("descriptor dimensions must be ND=2 and NI=6")
        }
        let marker: [UInt8] = Array("FTPSTR:".utf8) + [13, 58, 10, 58, 13, 10, 58, 13, 0, 58, 129, 58, 16, 206, 58] + Array("ENDFTP".utf8)
        let actualMarker = Array(data[699..<727])
        guard actualMarker == marker || actualMarker.allSatisfy({ $0 == 0 }) || actualMarker.allSatisfy({ $0 == 32 }) else {
            throw SPKError.invalidFile("DAF transfer validation bytes are damaged")
        }
        let first = reader.integer(at: 76)
        let last = reader.integer(at: 80)
        let free = reader.integer(at: 84)
        let recordTotal = data.count / 1024
        guard first >= 2, first < recordTotal, last >= 2, last < recordTotal,
              free >= 385, free <= data.count / 8 + 1 else {
            throw SPKError.invalidFile("summary or free-address pointer is outside the file")
        }
        var parsed: [SPKSegment] = []
        var seen: Set<Int> = []
        var reserved = Set(1..<first)
        var current = first
        var previous = 0
        while current != 0 {
            guard current >= first, current < recordTotal, !seen.contains(current), !reserved.contains(current) else {
                throw SPKError.invalidFile("summary chain is cyclic or points outside the file")
            }
            seen.insert(current)
            reserved.insert(current)
            reserved.insert(current + 1)
            let offset = (current - 1) * 1024
            let next = try Self.metadataInteger(reader.double(at: offset), maximum: recordTotal, label: "next summary")
            let prior = try Self.metadataInteger(reader.double(at: offset + 8), maximum: recordTotal, label: "previous summary")
            let count = try Self.metadataInteger(reader.double(at: offset + 16), maximum: 25, label: "summary count")
            guard prior == previous else { throw SPKError.invalidFile("summary backward link is inconsistent") }
            for index in 0..<count {
                let at = offset + 24 + index * 40
                let start = reader.double(at: at)
                let end = reader.double(at: at + 8)
                let target = reader.integer(at: at + 16)
                let center = reader.integer(at: at + 20)
                let frame = reader.integer(at: at + 24)
                let kind = reader.integer(at: at + 28)
                let begin = reader.integer(at: at + 32)
                let finish = reader.integer(at: at + 36)
                guard start.isFinite, end.isFinite, start <= end else {
                    throw SPKError.invalidFile("segment coverage must be finite and ordered")
                }
                guard target != center else { throw SPKError.invalidFile("segment target must differ from its center") }
                guard kind == 2 || kind == 3 else { throw SPKError.unsupportedType(kind) }
                guard frame == 1 else { throw SPKError.unsupportedFrame(frame) }
                guard begin >= 1, begin <= finish, finish < free, finish - begin + 1 >= 9 else {
                    throw SPKError.invalidFile("segment array addresses are outside allocated data")
                }
                let directory = (finish - 4) * 8
                let initial = reader.double(at: directory)
                let interval = reader.double(at: directory + 8)
                let size = try Self.metadataInteger(reader.double(at: directory + 16), maximum: finish - begin + 1, label: "record size")
                let records = try Self.metadataInteger(reader.double(at: directory + 24), maximum: finish - begin + 1, label: "record count")
                let dimensions = kind == 2 ? 3 : 6
                guard size >= dimensions + 2, (size - 2) % dimensions == 0, records >= 1,
                      size * records + 4 == finish - begin + 1 else {
                    throw SPKError.invalidFile("directory dimensions do not match its array")
                }
                let terminal = initial + interval * Double(records)
                guard initial.isFinite, interval.isFinite, interval > 0, terminal.isFinite,
                      initial <= start, end <= terminal else {
                    throw SPKError.invalidFile("directory does not cover the segment time interval")
                }
                for record in 0..<records {
                    let recordAt = (begin - 1 + record * size) * 8
                    let midpoint = reader.double(at: recordAt)
                    let radius = reader.double(at: recordAt + 8)
                    let expectedMidpoint = initial + (Double(record) + 0.5) * interval
                    let tolerance = max(1.0, abs(expectedMidpoint), interval) * 8.0 * Double.ulpOfOne
                    guard midpoint.isFinite, radius.isFinite, radius > 0,
                          abs(midpoint - expectedMidpoint) <= tolerance,
                          abs(2.0 * radius - interval) <= tolerance else {
                        throw SPKError.invalidFile("record midpoint or radius disagrees with its directory")
                    }
                }
                let nameAt = offset + 1024 + index * 40
                let name = String(decoding: data[nameAt..<nameAt + 40], as: UTF8.self)
                    .trimmingCharacters(in: CharacterSet(charactersIn: " \0"))
                parsed.append(SPKSegment(startSeconds: start, endSeconds: end, target: target,
                    center: center, frame: frame, dataType: kind, firstAddress: begin,
                    lastAddress: finish, initialEpoch: initial, intervalLength: interval,
                    recordSize: size, recordCount: records, name: name))
            }
            previous = current
            current = next
        }
        guard previous == last else { throw SPKError.invalidFile("final summary pointer is inconsistent") }
        var priorEnd = 0
        for segment in parsed.sorted(by: { $0.firstAddress < $1.firstAddress }) {
            guard segment.firstAddress > priorEnd else { throw SPKError.invalidFile("segment arrays overlap") }
            priorEnd = segment.lastAddress
            let startRecord = (segment.firstAddress - 1) / 128 + 1
            let endRecord = (segment.lastAddress - 1) / 128 + 1
            guard !reserved.contains(where: { startRecord <= $0 && $0 <= endRecord }) else {
                throw SPKError.invalidFile("data array overlaps DAF metadata")
            }
        }
        self.data = data
        self.littleEndian = little
        self.segments = parsed
        self.segmentsByTarget = Dictionary(grouping: parsed, by: \.target)
    }

    private static func metadataInteger(_ value: Double, maximum: Int, label: String) throws -> Int {
        guard value.isFinite, value >= 0, value <= Double(maximum), value == value.rounded(.down) else {
            throw SPKError.invalidFile("invalid integer \(label) in DAF metadata")
        }
        return Int(value)
    }

    private static func clenshaw(_ coefficients: ArraySlice<Double>, x: Double) -> (Double, Double) {
        var b1 = 0.0, b2 = 0.0, d1 = 0.0, d2 = 0.0
        let twiceX = 2.0 * x
        for coefficient in coefficients.dropFirst().reversed() {
            let b0 = ((twiceX * b1) - b2) + coefficient
            let d0 = ((2.0 * b1) + (twiceX * d1)) - d2
            b2 = b1; b1 = b0; d2 = d1; d1 = d0
        }
        let value = ((x * b1) - b2) + coefficients[coefficients.startIndex]
        let derivative = (b1 + (x * d1)) - d2
        return (value, derivative)
    }

    public func segmentState(_ segment: SPKSegment, tdbSeconds: Double) throws -> StateVector {
        guard segments.contains(segment) else { throw SPKError.invalidFile("segment does not belong to this SPK") }
        return try evaluateSegment(segment, tdbSeconds: tdbSeconds)
    }

    private func evaluateSegment(_ segment: SPKSegment, tdbSeconds: Double) throws -> StateVector {
        guard tdbSeconds.isFinite else { throw SPKError.invalidTime }
        guard segment.startSeconds <= tdbSeconds, tdbSeconds <= segment.endSeconds else {
            throw SPKError.coverage(target: segment.target, seconds: tdbSeconds,
                                    start: segment.startSeconds, end: segment.endSeconds)
        }
        var record = min(Int(((tdbSeconds - segment.initialEpoch) / segment.intervalLength).rounded(.down)), segment.recordCount - 1)
        let reader = BinaryReader(data: data, littleEndian: littleEndian)
        func bounds(_ index: Int) -> (Double, Double) {
            let at = (segment.firstAddress - 1 + index * segment.recordSize) * 8
            let midpoint = reader.double(at: at)
            let radius = reader.double(at: at + 8)
            return (midpoint - radius, midpoint + radius)
        }
        // Correct cancellation in the INIT-based estimate using raw record epochs.
        while record > 0 && tdbSeconds < bounds(record).0 { record -= 1 }
        while record + 1 < segment.recordCount && tdbSeconds >= bounds(record).1 { record += 1 }
        let offset = (segment.firstAddress - 1 + record * segment.recordSize) * 8
        let words = reader.doubles(at: offset, count: segment.recordSize)
        guard words.allSatisfy(\.isFinite) else { throw SPKError.invalidFile("record contains non-finite coefficients") }
        let x = (tdbSeconds - words[0]) / words[1]
        let dimensions = segment.dataType == 2 ? 3 : 6
        let size = (segment.recordSize - 2) / dimensions
        var values: [Double] = []
        var derivatives: [Double] = []
        for component in 0..<dimensions {
            let at = 2 + component * size
            let (value, derivative) = Self.clenshaw(words[at..<at + size], x: x)
            values.append(value)
            derivatives.append(derivative / words[1])
        }
        return StateVector(position: Array(values.prefix(3)),
                           velocity: dimensions == 3 ? derivatives : Array(values.suffix(3)))
    }

    public func state(target: Int, center: Int = 0, tdbSeconds: Double) throws -> StateVector {
        guard tdbSeconds.isFinite else { throw SPKError.invalidTime }
        if target == center { return .zero }
        func active(_ target: Int) -> SPKSegment? {
            segmentsByTarget[target]?.last { $0.startSeconds <= tdbSeconds && tdbSeconds <= $0.endSeconds }
        }
        var targetPath = [target: StateVector.zero]
        var body = target
        var accumulated = StateVector.zero
        while let segment = active(body) {
            accumulated = accumulated + (try evaluateSegment(segment, tdbSeconds: tdbSeconds))
            body = segment.center
            guard targetPath[body] == nil else { throw SPKError.cycle(body) }
            targetPath[body] = accumulated
            if body == center { return accumulated }
        }
        body = center
        accumulated = .zero
        var visited: Set<Int> = []
        while targetPath[body] == nil {
            guard !visited.contains(body) else { throw SPKError.cycle(body) }
            visited.insert(body)
            guard let segment = active(body) else {
                for endpoint in [target, center] {
                    let available = segmentsByTarget[endpoint] ?? []
                    if active(endpoint) == nil, let lower = available.map(\.startSeconds).min(),
                       let upper = available.map(\.endSeconds).max() {
                        throw SPKError.coverage(target: endpoint, seconds: tdbSeconds, start: lower, end: upper)
                    }
                }
                throw SPKError.missingPath(target: target, center: center, seconds: tdbSeconds)
            }
            accumulated = accumulated + (try evaluateSegment(segment, tdbSeconds: tdbSeconds))
            body = segment.center
        }
        return targetPath[body]! - accumulated
    }
}

private struct BinaryReader {
    let data: Data
    let littleEndian: Bool

    func integer(at offset: Int) -> Int {
        let value = data.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: offset, as: UInt32.self) }
        return Int(Int32(bitPattern: littleEndian ? UInt32(littleEndian: value) : UInt32(bigEndian: value)))
    }

    func doubles(at offset: Int, count: Int) -> [Double] {
        data.withUnsafeBytes { buffer in
            (0..<count).map { index in
                let value = buffer.loadUnaligned(fromByteOffset: offset + index * 8, as: UInt64.self)
                return Double(bitPattern: littleEndian ? UInt64(littleEndian: value) : UInt64(bigEndian: value))
            }
        }
    }

    func double(at offset: Int) -> Double {
        let value = data.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: offset, as: UInt64.self) }
        return Double(bitPattern: littleEndian ? UInt64(littleEndian: value) : UInt64(bigEndian: value))
    }
}
