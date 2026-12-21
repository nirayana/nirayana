// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana

@Test func immutableKernelStorage() throws {
    let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
        .deletingLastPathComponent().deletingLastPathComponent()
    var bytes = try Data(contentsOf: root.appendingPathComponent("tests/data/de440-test.bsp"))
    let kernel = try SPK(data: bytes)
    let expected = try kernel.state(target: 301, center: 399, tdbSeconds: 0)
    bytes.resetBytes(in: 0..<bytes.count)
    #expect(kernel.storageByteCount == bytes.count)
    #expect(try kernel.state(target: 301, center: 399, tdbSeconds: 0) == expected)
}
