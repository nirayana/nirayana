// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

let timeNote = "Clock times minus their offset are read as UT1. UTC differs from UT1 by less than 0.9 s; no correction is applied."

/// Calendar text at the given offset, rounded to milliseconds or whole seconds.
func clockText(_ ut: JulianDate, offsetSeconds: Int = 0, milliseconds: Bool = false) throws -> String {
    let unit = milliseconds ? 0.001 : 1.0
    let date = try ut.addingSeconds(Double(offsetSeconds) + unit / 2).toCalendar()
    let ticks = Int(date.hour * 3600 / unit)
    let seconds = milliseconds ? ticks / 1000 : ticks
    let year = (date.year < 0 ? "-" : "") + padded(abs(date.year), 4)
    let day = "\(year)-\(padded(date.month))-\(padded(date.day))"
    let time = "\(padded(seconds / 3600)):\(padded(seconds / 60 % 60)):\(padded(seconds % 60))"
    return milliseconds ? "\(day)T\(time).\(padded(ticks % 1000, 3))" : "\(day) \(time)"
}

func fixed(_ value: Double, _ places: Int) -> String { String(format: "%.\(places)f", value) }

/// Sign and position within it, cut to the arcsecond so a body never appears in the next sign early.
func signText(_ longitude: Double) -> String {
    let signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
                 "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    let index = min(11, Int(longitude / 30))
    let arcseconds = Int((longitude - Double(index) * 30) * 3600)
    let degrees = padded(arcseconds / 3600)
    return "\(degrees)°\(padded(arcseconds / 60 % 60))'\(padded(arcseconds % 60))\" \(signs[index])"
}

/// Left-aligned text columns; columns listed in `right` are right-aligned.
func table(_ rows: [[String]], right: Set<Int> = []) -> String {
    let widths = rows[0].indices.map { column in rows.map { $0[column].count }.max() ?? 0 }
    return rows.map { row in
        var line = row.indices.map { column in
            let space = String(repeating: " ", count: widths[column] - row[column].count)
            return right.contains(column) ? space + row[column] : row[column] + space
        }.joined(separator: "  ")
        while line.last == " " { line.removeLast() }
        return line
    }.joined(separator: "\n")
}

struct TimeJSON: Encodable {
    let ut1, local, utc_offset: String
    let jd_ut1, jd_tt, delta_t_seconds: Double

    init(_ instant: Instant, _ offset: ClockOffset) throws {
        ut1 = try clockText(instant.ut, milliseconds: true)
        local = try clockText(instant.ut, offsetSeconds: offset.seconds, milliseconds: true)
        utc_offset = offset.label
        jd_ut1 = instant.ut.value
        jd_tt = instant.tt.value
        delta_t_seconds = instant.deltaTSeconds
    }
}

func json(_ value: some Encodable) throws -> String {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    return String(decoding: try encoder.encode(value), as: UTF8.self)
}
