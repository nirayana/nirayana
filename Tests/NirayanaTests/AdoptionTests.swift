// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana

private let adoptionRoot = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
    .deletingLastPathComponent().deletingLastPathComponent()

@Test func publicAdoptionQuantities() throws {
    for year in [1800,2000,2200] {
        let time = try Instant(year: year,month: 1,day: 1)
        let value = time.earthOrientation()
        #expect(value.meanObliquity > 20 && value.meanObliquity < 25)
        #expect(abs(value.trueObliquity-value.meanObliquity-value.nutationObliquity) < 1e-13)
        let angles = try time.angles(latitude: 45,longitude: 0)
        #expect(angles.wholeSignCusps.count == 12)
        #expect(angles.wholeSignCusps[0] == floor(angles.ascendant/30)*30)
    }
}

@Test func eclipseExtendedWindowAndCoverage() throws {
    let eph = try Ephemeris(url: adoptionRoot.appendingPathComponent("tests/data/de440-test.bsp"))
    let start = try Instant(year: 2000,month: 1,day: 1)
    #expect(try eph.nextSolarEclipse(after: start,windowDays: 730) == eph.nextSolarEclipse(after: start))
    #expect(try eph.nextLunarEclipse(after: start,windowDays: 730) == eph.nextLunarEclipse(after: start))
    #expect(throws: SPKError.self) {
        try eph.nextSolarEclipse(after: Instant(year: 2029,month: 1,day: 1),windowDays: 730)
    }
}

@Test func predictiveSeriesPreservesAccurateRoots() throws {
    let eph = try Ephemeris(url: adoptionRoot.appendingPathComponent("tests/data/de440-test.bsp"))
    let start = try CalendarDate(year: 2025,month: 6,day: 15).toJulianDate()
    for latitude in [0.0,45,60,64.1466,-78.4645] {
        let observer = try Observer(latitude: latitude,longitude: 0)
        let fast = try eph.riseSetSeries(.sun,start: start,days: 9,at: observer)
        let slow = try eph.riseSetSeries(.sun,start: start,days: 9,at: observer,
                                        options: EventOptions(searchStrategy: .scan))
        for (first,last) in zip(fast,slow) {
            for (a,b) in [(first.rise,last.rise),(first.set,last.set)] {
                if case .event(let t) = a, case .event(let u) = b {
                    let seconds = Double(t.ut.dayNumber-u.ut.dayNumber)*86400+(t.ut.hour-u.ut.hour)*3600
                    #expect(abs(seconds) <= 1e-6)
                    let altitude = try eph.eventAltitude(.sun,at: t,observer: observer)
                    #expect(abs(altitude.clearance) < 1e-8)
                    if latitude == 64.1466 || latitude == -78.4645 { #expect(t == u) }
                } else { #expect(a == b) }
            }
        }
    }
}

@Test func dailySolarConditioningPreservesScanRoots() throws {
    let eph = try Ephemeris(url: adoptionRoot.appendingPathComponent("tests/data/de440-test.bsp"))
    for (latitude,month) in [(60.17,6),(64.1466,3),(64.1466,6),(69.6492,3),(69.6492,6),(69.6492,12),(-78.4645,9),(-78.4645,12),(90.0,3)] {
        let observer = try Observer(latitude: latitude,longitude: 0)
        let start = try CalendarDate(year: 2025,month: month,day: 21).toJulianDate()
        let fast = try eph.riseSetSeries(.sun,start: start,days: 2,at: observer)
        let scan = try eph.riseSetSeries(.sun,start: start,days: 2,at: observer,options: EventOptions(searchStrategy: .scan))
        for (a,b) in zip(fast,scan) {
            for (x,y) in [(a.rise,b.rise),(a.set,b.set)] {
                if case .event(let t) = x, case .event(let u) = y {
                    let seconds = Double(t.ut.dayNumber-u.ut.dayNumber)*86400+(t.ut.hour-u.ut.hour)*3600
                    #expect(abs(seconds) <= 1e-6)
                } else { #expect(x == y) }
            }
        }
    }
}
