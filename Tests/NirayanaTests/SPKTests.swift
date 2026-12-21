// SPDX-License-Identifier: MIT
import Foundation
import Testing
@testable import Nirayana

// Structural polynomial fixtures verify algebra, not independent astronomy values.
private struct PolynomialSegment {
    let target: Int
    let center: Int
    let kind: Int
    let coefficients: [[Double]]
}

private func putInteger(_ value: Int, into data: inout Data, at offset: Int, little: Bool = true) {
    let bits = UInt32(bitPattern: Int32(value))
    var encoded = little ? bits.littleEndian : bits.bigEndian
    withUnsafeBytes(of: &encoded) { data.replaceSubrange(offset..<offset + 4, with: $0) }
}

private func putDouble(_ value: Double, into data: inout Data, at offset: Int, little: Bool = true) {
    var encoded = little ? value.bitPattern.littleEndian : value.bitPattern.bigEndian
    withUnsafeBytes(of: &encoded) { data.replaceSubrange(offset..<offset + 8, with: $0) }
}

private func syntheticSPK(_ segments: [PolynomialSegment]? = nil, little: Bool = true) -> Data {
    let specifications = segments ?? [PolynomialSegment(target: 301, center: 3, kind: 2,
        coefficients: [[1, 2, 3, 4], [0, 0, 0, 0], [7, 0, 0, 0]])]
    var data = Data(repeating: 0, count: 3072)
    data.replaceSubrange(0..<8, with: "DAF/SPK ".utf8)
    putInteger(2, into: &data, at: 8, little: little)
    putInteger(6, into: &data, at: 12, little: little)
    putInteger(2, into: &data, at: 76, little: little)
    putInteger(2, into: &data, at: 80, little: little)
    data.replaceSubrange(88..<96, with: (little ? "LTL-IEEE" : "BIG-IEEE").utf8)
    let marker = Array("FTPSTR:".utf8) + [13, 58, 10, 58, 13, 10, 58, 13, 0, 58, 129, 58, 16, 206, 58] + Array("ENDFTP".utf8)
    data.replaceSubrange(699..<727, with: marker)
    putDouble(Double(specifications.count), into: &data, at: 1040, little: little)
    var first = 385
    for (index, spec) in specifications.enumerated() {
        let size = 2 + spec.coefficients.reduce(0) { $0 + $1.count }
        let coefficients = spec.coefficients.flatMap { $0 }
        let words = [0.0, 10.0] + coefficients + [20.0, 10.0] + coefficients + [-10, 20, Double(size), 2]
        let end = first + words.count - 1
        let at = 1048 + index * 40
        putDouble(-10, into: &data, at: at, little: little)
        putDouble(30, into: &data, at: at + 8, little: little)
        for (field, value) in [spec.target, spec.center, 1, spec.kind, first, end].enumerated() {
            putInteger(value, into: &data, at: at + 16 + field * 4, little: little)
        }
        let nameAt = 2048 + index * 40
        data.replaceSubrange(nameAt..<nameAt + 40, with: String(repeating: " ", count: 40).utf8)
        let arrayAt = data.count
        data.append(Data(repeating: 0, count: words.count * 8))
        for (word, value) in words.enumerated() {
            putDouble(value, into: &data, at: arrayAt + word * 8, little: little)
        }
        first = end + 1
    }
    putInteger(first, into: &data, at: 84, little: little)
    data.append(Data(repeating: 0, count: (1024 - data.count % 1024) % 1024))
    return data
}

private func constantSegment(_ target: Int, _ center: Int, _ value: Double) -> PolynomialSegment {
    PolynomialSegment(target: target, center: center, kind: 2, coefficients: [[value], [0], [0]])
}

@Test func type2PolynomialAndEndpoints() throws {
    for little in [true, false] {
        let kernel = try SPK(data: syntheticSPK(little: little))
        for seconds in [-10.0, -7.5, 0, 9, 10, 20, 30] {
            let midpoint = seconds < 10 ? 0.0 : 20.0
            let x = (seconds - midpoint) / 10.0
            let result = try kernel.state(target: 301, center: 3, tdbSeconds: seconds)
            let position = 16.0 * x * x * x + 6.0 * x * x - 10.0 * x - 2.0
            let velocity = (48.0 * x * x + 12.0 * x - 10.0) / 10.0
            #expect(abs(result.position[0] - position) < 1e-13)
            #expect(abs(result.velocity[0] - velocity) < 1e-13)
            #expect(result.position[1...] == [0.0, 7.0])
            #expect(result.velocity[1...] == [0.0, 0.0])
        }
        #expect(try kernel.state(target: 301, center: 3, tdbSeconds: 10.0.nextDown).position[0] > 9.9)
        #expect(try kernel.state(target: 301, center: 3, tdbSeconds: 10.0).position[0] == -2.0)
        for seconds in [(-10.0).nextDown, 30.0.nextUp, Double.nan, Double.infinity] {
            #expect(throws: SPKError.self) { try kernel.state(target: 301, center: 3, tdbSeconds: seconds) }
        }
    }
}

@Test func type3StoredVelocity() throws {
    let coefficients: [[Double]] = [[1, 2], [3, 4], [5, 6], [11, 12], [13, 14], [15, 16]]
    for little in [true, false] {
        let kernel = try SPK(data: syntheticSPK([PolynomialSegment(target: 1, center: 0, kind: 3, coefficients: coefficients)], little: little))
        for (seconds, x) in [(-10.0, -1.0), (0.0, 0.0), (30.0, 1.0)] {
            let state = try kernel.state(target: 1, tdbSeconds: seconds)
            #expect(state.position == coefficients.prefix(3).map { $0[0] + $0[1] * x })
            #expect(state.velocity == coefficients.suffix(3).map { $0[0] + $0[1] * x })
        }
    }
}

@Test func bodyChainsAndPriority() throws {
    var specifications = [constantSegment(301, 3, 2), constantSegment(399, 3, -1), constantSegment(3, 0, 1e18)]
    let kernel = try SPK(data: syntheticSPK(specifications))
    #expect(try kernel.state(target: 301, center: 399, tdbSeconds: 0).position[0] == 3)
    #expect(try kernel.state(target: 399, center: 301, tdbSeconds: 0).position[0] == -3)
    #expect(try kernel.state(target: 555, center: 555, tdbSeconds: 0) == .zero)
    specifications.append(constantSegment(301, 0, 9))
    let priority = try SPK(data: syntheticSPK(specifications))
    #expect(try priority.state(target: 301, tdbSeconds: 0).position[0] == 9)
    #expect(try priority.state(target: 301, center: 3, tdbSeconds: 0).position[0] == 9 - 1e18)
    #expect(throws: SPKError.self) { try kernel.state(target: 999, tdbSeconds: 0) }
    let cyclic = try SPK(data: syntheticSPK([constantSegment(1, 2, 1), constantSegment(2, 1, 1)]))
    #expect(throws: SPKError.self) { try cyclic.state(target: 1, tdbSeconds: 0) }
}

@Test func malformedDAFMetadata() {
    for (offset, value) in [(8, 3), (76, 99), (80, 3), (84, 999999), (1080, -1), (1084, 999999)] {
        var data = syntheticSPK()
        putInteger(value, into: &data, at: offset)
        #expect(throws: SPKError.self) { try SPK(data: data) }
    }
    for (offset, value) in [(1024, 2.0), (1032, 1.0), (1040, 26.0), (1040, .nan), (1048, 31.0), (3072, 1.0), (3080, 0.0), (3320, 3.5)] {
        var data = syntheticSPK()
        putDouble(value, into: &data, at: offset)
        #expect(throws: SPKError.self) { try SPK(data: data) }
    }
}

@Test func truncatedUnsupportedAndNonfiniteDAF() throws {
    let original = syntheticSPK()
    for length in [0, 8, 1024, 2048, original.count - 1] {
        #expect(throws: SPKError.self) { try SPK(data: original.prefix(length)) }
    }
    for offset in [0, 699, 88] {
        var data = original
        data[offset] = 88
        #expect(throws: SPKError.self) { try SPK(data: data) }
    }
    for (offset, value) in [(1072, 2), (1076, 20)] {
        var data = original
        putInteger(value, into: &data, at: offset)
        #expect(throws: SPKError.self) { try SPK(data: data) }
    }
    var data = original
    putDouble(.infinity, into: &data, at: 3088)
    let kernel = try SPK(data: data)
    #expect(throws: SPKError.self) { try kernel.state(target: 301, center: 3, tdbSeconds: 0) }
}

@Test func immutableConcurrentSPK() async throws {
    var original = syntheticSPK()
    let kernel = try SPK(data: original)
    original.resetBytes(in: 0..<original.count)
    let expected = try kernel.state(target: 301, center: 3, tdbSeconds: 0)
    try await withThrowingTaskGroup(of: StateVector.self) { group in
        for _ in 0..<64 { group.addTask { try kernel.state(target: 301, center: 3, tdbSeconds: 0) } }
        for try await state in group { #expect(state == expected) }
    }
}

private struct SPKReference: Decodable {
    let id: String
    let fn: String
    let input: Input
    let expect: Expected
    let conventions: Conventions

    struct Input: Decodable {
        let target: Int
        let center: Int
        let tdb_seconds: Double
    }
    struct Expected: Decodable {
        let component: Int
        let value: Double
    }
    struct Conventions: Decodable {
        let units: String
        let astronomical_unit_km: Double
        let tolerance: Double
    }
}

private func checkJPLVectors(kernelURL: URL, vectorsURL: URL) throws {
    let kernel = try SPK(url: kernelURL)
    let lines = try String(contentsOf: vectorsURL, encoding: .utf8).split(separator: "\n")
    let decoder = JSONDecoder()
    var errorsByUnit: [String: [Double]] = [:]
    var failuresByUnit: [String: Int] = [:]
    for line in lines {
        let vector = try decoder.decode(SPKReference.self, from: Data(line.utf8))
        #expect(vector.fn == "spk")
        #expect((1...6).contains(vector.expect.component))
        let state = try kernel.state(target: vector.input.target, center: vector.input.center, tdbSeconds: vector.input.tdb_seconds)
        let component = vector.expect.component
        let raw = component <= 3 ? state.position[component - 1] : state.velocity[component - 4]
        #expect(vector.conventions.units == (component <= 3 ? "au" : "au/day"))
        let normalized = raw / vector.conventions.astronomical_unit_km
        let actual = component <= 3 ? normalized : normalized * 86400.0
        let error = abs(actual - vector.expect.value)
        errorsByUnit[vector.conventions.units, default: []].append(error)
        if error > vector.conventions.tolerance { failuresByUnit[vector.conventions.units, default: 0] += 1 }
        #expect(error <= vector.conventions.tolerance, "\(vector.id): error \(error) exceeds \(vector.conventions.tolerance)")
    }
    #expect(!errorsByUnit.isEmpty)
    var report = "| fn | units | count | maximum error | p99 error | failures |\n|---|---|---:|---:|---:|---:|\n"
    for units in errorsByUnit.keys.sorted() {
        let ordered = errorsByUnit[units]!.sorted()
        let percentile = ordered[min(ordered.count - 1, Int(ceil(Double(ordered.count) * 0.99)) - 1)]
        let failures = failuresByUnit[units, default: 0]
        report += "| spk | \(units) | \(ordered.count) | \(ordered.last ?? 0) | \(percentile) | \(failures) |\n"
    }
    print(report)
    if let directory = ProcessInfo.processInfo.environment["NIRAYANA_SWIFT_REPORT_DIR"] {
        let destination = URL(fileURLWithPath: directory, isDirectory: true)
        try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
        try report.write(to: destination.appendingPathComponent(vectorsURL.deletingPathExtension().lastPathComponent + "-swift.md"),
                         atomically: true, encoding: .utf8)
    }
}

@Test func jplTestpoSharedVectors() throws {
    let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    try checkJPLVectors(kernelURL: root.appendingPathComponent("tests/data/de440-test.bsp"),
                        vectorsURL: root.appendingPathComponent("tests/vectors/spk-testpo.jsonl"))
}

@Test(.enabled(if: ProcessInfo.processInfo.environment["NIRAYANA_DE440"] != nil
                && ProcessInfo.processInfo.environment["NIRAYANA_FULL_VECTORS"] != nil))
func jplTestpoFullRangeWhenConfigured() throws {
    let environment = ProcessInfo.processInfo.environment
    guard let kernel = environment["NIRAYANA_DE440"], let vectors = environment["NIRAYANA_FULL_VECTORS"] else { return }
    try checkJPLVectors(kernelURL: URL(fileURLWithPath: kernel), vectorsURL: URL(fileURLWithPath: vectors))
}
