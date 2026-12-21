// SPDX-License-Identifier: MIT
import Foundation

public enum CalendarError: Error, Sendable, Equatable, CustomStringConvertible {
    case invalidDate(String)
    public var description: String {
        switch self { case .invalidDate(let message): return message }
    }
}

public enum CalendarSystem: String, Sendable, Codable, CaseIterable {
    case gregorian
    case julian
}

private func floorDivide(_ a: Int, _ b: Int) -> Int {
    let quotient = a / b
    return a % b < 0 ? quotient - 1 : quotient
}

private func yearStart(_ year: Int, _ calendar: CalendarSystem) -> Int {
    let prior = year - 1
    let result = 365 * prior + floorDivide(prior, 4)
    if calendar == .gregorian {
        return 1721426 + result - floorDivide(prior, 100) + floorDivide(prior, 400)
    }
    return 1721424 + result
}

private func monthDays(_ year: Int, _ month: Int, _ calendar: CalendarSystem) -> Int {
    if month == 2 {
        let leap = year % 4 == 0 && (calendar == .julian || year % 100 != 0 || year % 400 == 0)
        return leap ? 29 : 28
    }
    return [4, 6, 9, 11].contains(month) ? 30 : 31
}

public struct CalendarDate: Sendable, Equatable {
    public let year: Int
    public let month: Int
    public let day: Int
    public let hour: Double
    public let calendar: CalendarSystem

    public init(year: Int, month: Int, day: Int, hour: Double = 0, calendar: CalendarSystem = .gregorian) throws {
        guard (-1_000_000...1_000_000).contains(year) else {
            throw CalendarError.invalidDate("year must be in -1000000...1000000")
        }
        guard (1...12).contains(month) else {
            throw CalendarError.invalidDate("month must be in 1...12")
        }
        guard (1...monthDays(year, month, calendar)).contains(day) else {
            throw CalendarError.invalidDate("day is invalid for the selected month and calendar")
        }
        guard hour.isFinite && hour >= 0 && hour < 24 else {
            throw CalendarError.invalidDate("decimal hour must be finite and in [0, 24)")
        }
        self.year = year; self.month = month; self.day = day
        self.hour = hour; self.calendar = calendar
    }

    public func toJulianDate() throws -> JulianDate {
        var dayNumber = yearStart(year, calendar)
        if month > 1 {
            for index in 1..<month { dayNumber += monthDays(year, index, calendar) }
        }
        return try JulianDate(dayNumber: dayNumber + day - 1, hour: hour)
    }

    /// Monday=0 through Sunday=6.
    public var dayOfWeek: Int {
        var dayNumber = yearStart(year, calendar) + day - 1
        if month > 1 {
            for index in 1..<month { dayNumber += monthDays(year, index, calendar) }
        }
        return (dayNumber % 7 + 7) % 7
    }
}

/// Split JD retaining the exact input decimal hour. Scalar `value` is rounded.
public struct JulianDate: Sendable, Equatable {
    public let dayNumber: Int
    public let hour: Double

    public init(dayNumber: Int, hour: Double = 0) throws {
        guard (-364_000_000...368_000_000).contains(dayNumber) else {
            throw CalendarError.invalidDate("Julian day number is outside the supported calendar range")
        }
        guard hour.isFinite && hour >= 0 && hour < 24 else {
            throw CalendarError.invalidDate("decimal hour must be finite and in [0, 24)")
        }
        self.dayNumber = dayNumber; self.hour = hour
    }

    public init(_ value: Double) throws {
        guard value.isFinite && value >= -364_000_000 && value <= 368_000_000 else {
            throw CalendarError.invalidDate("Julian date must be finite and within the calendar range")
        }
        let whole = floor(value)
        let fraction = value - whole
        let dayNumber = Int(fraction < 0.5 ? whole : whole + 1)
        let hour = ((value - Double(dayNumber)) + 0.5) * 24.0
        try self.init(dayNumber: dayNumber, hour: hour)
    }

    public var value: Double { (Double(dayNumber) - 0.5) + hour / 24.0 }
    public var parts: (Double, Double) { (Double(dayNumber) - 0.5, hour / 24.0) }
    /// Monday=0 through Sunday=6.
    public var dayOfWeek: Int { (dayNumber % 7 + 7) % 7 }

    public func addingSeconds(_ seconds: Double) throws -> JulianDate {
        guard seconds.isFinite else { throw CalendarError.invalidDate("time offset must be finite") }
        let hours = hour + seconds / 3600.0
        guard hours.isFinite && abs(hours) <= 24.0 * 732_000_000 else {
            throw CalendarError.invalidDate("time offset exceeds supported calendar range")
        }
        var carry = Int(floor(hours / 24.0))
        var remainder = hours - Double(carry) * 24.0
        if remainder >= 24.0 { carry += 1; remainder = 0.0 }
        return try JulianDate(dayNumber: dayNumber + carry, hour: remainder)
    }

    public func toCalendar(_ calendar: CalendarSystem = .gregorian) throws -> CalendarDate {
        guard dayNumber >= yearStart(-1_000_000, calendar) && dayNumber < yearStart(1_000_001, calendar) else {
            throw CalendarError.invalidDate("Julian date lies outside years -1000000...1000000")
        }
        var low = -1_000_000
        var high = 1_000_001
        while high - low > 1 {
            let middle = floorDivide(low + high, 2)
            if yearStart(middle, calendar) <= dayNumber { low = middle } else { high = middle }
        }
        var remaining = dayNumber - yearStart(low, calendar)
        var month = 1
        while remaining >= monthDays(low, month, calendar) {
            remaining -= monthDays(low, month, calendar)
            month += 1
        }
        return try CalendarDate(year: low, month: month, day: remaining + 1, hour: hour, calendar: calendar)
    }

    public func decimalYear() throws -> Double {
        let date = try toCalendar()
        let elapsed = Double(dayNumber - yearStart(date.year, .gregorian)) + hour / 24.0
        let length = yearStart(date.year + 1, .gregorian) - yearStart(date.year, .gregorian)
        return Double(date.year) + elapsed / Double(length)
    }
}
