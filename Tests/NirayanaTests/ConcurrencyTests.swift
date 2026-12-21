// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana

@Test func sharedEphemerisStrictConcurrency() async throws {
    let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
        .deletingLastPathComponent().deletingLastPathComponent()
    let url = root.appendingPathComponent("tests/data/de440-test.bsp")
    let ephemeris = try Ephemeris(url: url)
    #expect(ephemeris.kernel.storageByteCount == 4_360_192)
    let instants = try (0..<32).map { index in
        try Instant(ut: JulianDate(dayNumber: 2451545 + index, hour: 12), deltaT: ConstantDeltaT(64))
    }
    let expected = try instants.map { try ephemeris.position(.moon, at: $0) }
    try await withThrowingTaskGroup(of: Void.self) { group in
        for worker in 0..<8 {
            group.addTask {
                for index in 0..<256 {
                    let slot = (index + worker) % instants.count
                    let value = try ephemeris.position(.moon, at: instants[slot])
                    #expect(value == expected[slot])
                }
            }
        }
        try await group.waitForAll()
    }
}
