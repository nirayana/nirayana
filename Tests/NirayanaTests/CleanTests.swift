// SPDX-License-Identifier: MIT
import Foundation
import Testing

@Test func repositoryPolicy() throws {
    let root = URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
    process.arguments = ["python3", root.appendingPathComponent("tools/check_clean.py").path]
    try process.run()
    process.waitUntilExit()
    #expect(process.terminationStatus == 0)
}
