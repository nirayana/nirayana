// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana

private struct CalendarReference: Decodable {
    let id: String
    let fn: String
    let input: Fields
    let expect: Fields
    let conventions: Convention
    struct Fields: Decodable {
        let direction: String?
        let year: Int?
        let month: Int?
        let day: Int?
        let hour: Double?
        let jd: Double?
    }
    struct Convention: Decodable { let calendar: CalendarSystem }
}

@Test func jplCalendarAnchors() throws {
    let root = URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    let text = try String(contentsOf: root.appendingPathComponent("tests/vectors/calendar-horizons.jsonl"), encoding: .utf8)
    var count = 0
    var failures = 0
    for line in text.split(separator: "\n") {
        let row = try JSONDecoder().decode(CalendarReference.self, from: Data(line.utf8))
        let valid: Bool
        if row.input.direction == "to_jd" {
            let date = try CalendarDate(year: #require(row.input.year), month: #require(row.input.month),
                                        day: #require(row.input.day), hour: #require(row.input.hour),
                                        calendar: row.conventions.calendar)
            valid = try date.toJulianDate().value == #require(row.expect.jd)
        } else {
            #expect(row.input.direction == "from_jd")
            let date = try JulianDate(#require(row.input.jd)).toCalendar(row.conventions.calendar)
            valid = date.year == row.expect.year && date.month == row.expect.month
                && date.day == row.expect.day && date.hour == row.expect.hour
        }
        #expect(row.fn == "calendar")
        #expect(valid, "calendar anchor \(row.id)")
        count += 1
        if !valid { failures += 1 }
    }
    #expect(count == 12)
    let report = "| fn | count | max field mismatch | p99 | failures |\n|---|---:|---:|---:|---:|\n| calendar | \(count) | \(failures == 0 ? 0 : 1) | \(failures == 0 ? 0 : 1) | \(failures) |\n"
    print(report)
    if let directory = ProcessInfo.processInfo.environment["NIRAYANA_SWIFT_REPORT_DIR"] {
        let destination = URL(fileURLWithPath: directory, isDirectory: true)
        try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
        try report.write(to: destination.appendingPathComponent("calendar-swift.md"), atomically: true, encoding: .utf8)
    }
}
