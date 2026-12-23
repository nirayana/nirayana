// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

/// A failure with the exit code scripts see. Codes are listed in the main help text.
struct CLIError: Error, Equatable {
    let code: Int32
    let message: String
    static func usage(_ message: String) -> CLIError { CLIError(code: 2, message: message) }
    static func missingData(_ message: String) -> CLIError { CLIError(code: 3, message: message) }
    static func outsideCoverage(_ message: String) -> CLIError { CLIError(code: 4, message: message) }
}

/// Options after the command name. Every value option takes the next word, so `--lon -0.13` works.
struct Arguments {
    private(set) var operands: [String] = []
    private var values: [String: String] = [:]
    private var flags: Set<String> = []

    init(_ words: [String], valueOptions: Set<String>, flagOptions: Set<String>) throws {
        var rest = words[...]
        while let word = rest.popFirst() {
            guard word.hasPrefix("-"), word != "-" else { operands.append(word); continue }
            let pieces = word.split(separator: "=", maxSplits: 1, omittingEmptySubsequences: false).map(String.init)
            let name = pieces[0]
            guard values[name] == nil, !flags.contains(name) else { throw CLIError.usage("\(name) was given twice") }
            if flagOptions.contains(name) {
                guard pieces.count == 1 else { throw CLIError.usage("\(name) takes no value") }
                flags.insert(name)
            } else if valueOptions.contains(name) {
                let value = pieces.count == 2 ? pieces[1] : rest.popFirst()
                guard let value, !value.isEmpty, !value.hasPrefix("--") else { throw CLIError.usage("\(name) needs a value") }
                values[name] = value
            } else {
                throw CLIError.usage("unknown option \(name)")
            }
        }
    }

    func has(_ flag: String) -> Bool { flags.contains(flag) }
    subscript(_ option: String) -> String? { values[option] }

    func requireOperands(_ names: [String]) throws {
        if operands.count < names.count { throw CLIError.usage("missing \(names[operands.count])") }
        if operands.count > names.count { throw CLIError.usage("unexpected argument '\(operands[names.count])'") }
    }

    func requiredNumber(_ option: String) throws -> Double {
        guard let text = values[option] else { throw CLIError.usage("\(option) is required") }
        guard let number = Double(text), number.isFinite else { throw CLIError.usage("\(option) must be a number, not '\(text)'") }
        return number
    }
}

/// Offset of the user's clock from UT1, such as `+05:30`.
struct ClockOffset: Equatable {
    let seconds: Int

    init(_ text: String?) throws {
        guard let text, text != "Z" else { seconds = 0; return }
        let digits = text.dropFirst().split(separator: ":", omittingEmptySubsequences: false)
        guard let sign = text.first, sign == "+" || sign == "-", digits.count == 2,
              let hours = twoDigits(digits[0]), let minutes = twoDigits(digits[1]),
              minutes < 60, hours * 60 + minutes <= 18 * 60 else {
            throw CLIError.usage("--utc-offset must look like +05:30 or -08:00, not '\(text)'")
        }
        seconds = (sign == "-" ? -1 : 1) * (hours * 60 + minutes) * 60
    }

    var label: String {
        let minutes = abs(seconds) / 60
        return (seconds < 0 ? "-" : "+") + padded(minutes / 60) + ":" + padded(minutes % 60)
    }
}

/// The library takes UT1. The clock reading minus its offset is used as UT1, and the output says so.
struct Moment {
    let ut: JulianDate
    let offset: ClockOffset

    init(ut: JulianDate, offset: ClockOffset) { self.ut = ut; self.offset = offset }

    init(_ arguments: Arguments, now: Date) throws {
        offset = try ClockOffset(arguments["--utc-offset"])
        guard let dateText = arguments["--date"] else {
            if arguments["--time"] != nil { throw CLIError.usage("--time needs --date") }
            ut = try JulianDate(dayNumber: 2440588).addingSeconds(now.timeIntervalSince1970)
            return
        }
        let parts = dateText.split(separator: "-", omittingEmptySubsequences: false)
        guard parts.count == 3, let year = digits(parts[0], count: 4), let month = twoDigits(parts[1]),
              let day = twoDigits(parts[2]) else {
            throw CLIError.usage("--date must look like 2026-12-25, not '\(dateText)'")
        }
        let hour = try arguments["--time"].map(Moment.decimalHour) ?? 0
        do {
            ut = try CalendarDate(year: year, month: month, day: day, hour: hour)
                .toJulianDate().addingSeconds(-Double(offset.seconds))
        } catch let error as CalendarError {
            throw CLIError.usage("--date \(dateText): \(error.description)")
        }
    }

    private static func decimalHour(_ text: String) throws -> Double {
        let parts = text.split(separator: ":", omittingEmptySubsequences: false)
        let seconds = parts.count == 3 ? parts[2].split(separator: ".", maxSplits: 1, omittingEmptySubsequences: false) : ["00"]
        guard parts.count == 2 || parts.count == 3, let hour = twoDigits(parts[0]), hour < 24,
              let minute = twoDigits(parts[1]), minute < 60, let whole = twoDigits(seconds[0]), whole < 60,
              seconds.count == 1 || digits(seconds[1], count: seconds[1].count) != nil,
              let second = Double(parts.count == 3 ? String(parts[2]) : "0") else {
            throw CLIError.usage("--time must look like 06:30 or 06:30:15.5, not '\(text)'")
        }
        return Double(hour) + Double(minute) / 60 + second / 3600
    }
}

private func digits(_ text: Substring, count: Int) -> Int? {
    guard !text.isEmpty, text.count == count, text.allSatisfy({ $0.isASCII && $0.isNumber }) else { return nil }
    return Int(text)
}
private func twoDigits(_ text: Substring) -> Int? { digits(text, count: 2) }

func padded(_ value: Int, _ width: Int = 2) -> String {
    let text = String(value)
    return String(repeating: "0", count: max(0, width - text.count)) + text
}
