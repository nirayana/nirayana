// SPDX-License-Identifier: MIT
import Testing
@testable import Nirayana

@Test func exactSplitCalendarRoundTrip() throws {
    // Structural checks, not external astronomical reference keys.
    for calendar in CalendarSystem.allCases {
        for year in [-1_000_000, -4801, -400, -1, 0, 1, 100, 400, 1582, 1900, 2000, 2024, 1_000_000] {
            for month in 1...12 {
                for hour in [0.0, 0.1, Double.leastNonzeroMagnitude, 12.0, 23.999999999999996] {
                    let original = try CalendarDate(year: year, month: month, day: 1, hour: hour, calendar: calendar)
                    #expect(try original.toJulianDate().toCalendar(calendar) == original)
                }
            }
        }
    }
}

@Test func calendarAdjacentDaysAndWeekdays() throws {
    for calendar in CalendarSystem.allCases {
        let first = try CalendarDate(year: 1999, month: 12, day: 31, calendar: calendar).toJulianDate()
        for offset in 0..<367 {
            let current = try first.addingSeconds(Double(offset) * 86400.0)
            #expect(try current.toCalendar(calendar).toJulianDate() == current)
            #expect(current.dayOfWeek == (first.dayOfWeek + offset) % 7)
        }
    }
}

@Test func gregorianLeapCycles() throws {
    for year in [-800, -400, 0, 400, 1600, 2000, 2400] {
        let first = try CalendarDate(year: year, month: 1, day: 1).toJulianDate()
        let last = try CalendarDate(year: year + 400, month: 1, day: 1).toJulianDate()
        #expect(last.dayNumber - first.dayNumber == 146097)
        #expect(first.dayOfWeek == last.dayOfWeek)
    }
}

@Test func invalidCalendarFields() {
    for fields in [(2001, 2, 29), (1900, 2, 29), (2000, 13, 1), (2000, 0, 1), (2000, 1, 0)] {
        #expect(throws: CalendarError.self) {
            try CalendarDate(year: fields.0, month: fields.1, day: fields.2)
        }
    }
    #expect(throws: CalendarError.self) { try CalendarDate(year: 2000, month: 1, day: 1, hour: 24) }
    #expect(throws: CalendarError.self) { try JulianDate(.nan) }
}

@Test func scalarCalendarRoundTrip() throws {
    for value in [-10000.5, -0.5, 0.0, 0.5, 1721425.5, 2451545.0, 2451545.123456, 3000000.999999] {
        #expect(try JulianDate(value).value == value)
    }
}

@Test func timeOffsetNormalization() throws {
    let original = try CalendarDate(year: 2000, month: 1, day: 1).toJulianDate()
    let prior = try original.addingSeconds(-1.0)
    #expect(prior.dayNumber == original.dayNumber - 1)
    #expect(prior.hour == 24.0 - 1.0 / 3600.0)
    #expect(throws: CalendarError.self) { try original.addingSeconds(.infinity) }
}
