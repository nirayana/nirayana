// SPDX-License-Identifier: MIT
import Foundation
import Testing
import Nirayana

private let eclipseRootURL = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
private func eclipseKernel() throws -> Ephemeris { try Ephemeris(url: eclipseRootURL.appendingPathComponent("tests/data/de440-test.bsp")) }
private func eclipseEpoch(_ year: Int, _ month: Int = 1, _ day: Int = 1) throws -> Instant {
    try Instant(year: year,month: month,day: day,deltaT: ConstantDeltaT(0))
}
private func eclipseCatalogue() throws -> [[String: Any]] {
    try String(contentsOf: eclipseRootURL.appendingPathComponent("tests/data/canon/catalogue.jsonl"),encoding: .utf8)
        .split(separator: "\n").map { try JSONSerialization.jsonObject(with: Data($0.utf8)) as! [String: Any] }
}
private func compareEclipseCanon(_ ephemeris: Ephemeris, _ start: Instant, _ end: Instant) throws {
    let keys = try eclipseCatalogue().filter { start.tt.value < ($0["tt_jd"] as! Double) && ($0["tt_jd"] as! Double) <= end.tt.value }
    let values = try ephemeris.eclipses(from: start,through: end,deltaT: ConstantDeltaT(0))
    #expect(values.count == keys.count)
    for (value,key) in zip(values,keys) {
        #expect(value.body.rawValue == key["body"] as! String)
        #expect(value.kind.rawValue == key["kind"] as! String)
        #expect(abs(value.time.tt.value-(key["tt_jd"] as! Double))*86400 < 60)
    }
}

@Test func eclipseCompleteCICanon() throws {
    try compareEclipseCanon(eclipseKernel(),eclipseEpoch(1990,1,2),eclipseEpoch(2029,12,31))
}
@Test func eclipseCompleteFullCanon() throws {
    guard let path = ProcessInfo.processInfo.environment["NIRAYANA_DE440"] else { return }
    let ephemeris = try Ephemeris(url: URL(fileURLWithPath: path))
    try compareEclipseCanon(ephemeris,eclipseEpoch(1850),eclipseEpoch(2150,1,21))
    let shallow = try ephemeris.nextSolarEclipse(after: eclipseEpoch(1986,10,1),windowDays: 5)
    #expect(shallow?.kind == .hybrid)
    // NASA shadow.html: table 1-4 distinguishes the two enlargement rules.
    let start = try eclipseEpoch(1856,10,13), end = try eclipseEpoch(1856,10,14)
    #expect(try ephemeris.eclipses(from: start,through: end,body: .lunar).first?.kind == .partial)
    #expect(try ephemeris.eclipses(from: start,through: end,body: .lunar,options: EclipseOptions(shadowEnlargement: .chauvenet)).first?.kind == .total)
}
@Test func eclipseSeasonEnumeration() throws {
    let values = try eclipseKernel().eclipses(from: eclipseEpoch(2000,7,1),through: eclipseEpoch(2000,8,1))
    #expect(values.map(\.body) == [.solar,.lunar,.solar])
}
@Test func eclipseStrictAfterAndEnd() throws {
    let eph = try eclipseKernel()
    let values = try eph.eclipses(from: eclipseEpoch(2023),through: eclipseEpoch(2024),deltaT: ConstantDeltaT(0))
    for value in values {
        let before = try Instant(tt: value.time.tt.addingSeconds(-0.001),deltaT: ConstantDeltaT(0))
        let after = try Instant(tt: value.time.tt.addingSeconds(0.001),deltaT: ConstantDeltaT(0))
        #expect(try eph.eclipses(from: before,through: value.time,body: value.body,deltaT: ConstantDeltaT(0)) == [value])
        #expect(try eph.eclipses(from: value.time,through: after).isEmpty)
        let next = try value.body == .solar ? eph.nextSolarEclipse(after: value.time) : eph.nextLunarEclipse(after: value.time)
        #expect(next != nil)
        #expect(next!.time.tt.value-value.time.tt.value > 20)
    }
}
@Test func eclipseNextWalk() throws {
    let eph = try eclipseKernel(), start = try eclipseEpoch(2000), end = try eclipseEpoch(2002)
    let values = try eph.eclipses(from: start,through: end,deltaT: ConstantDeltaT(0))
    for body in [EclipseBody.solar,.lunar] {
        var time = start
        for expected in values.filter({ $0.body == body }) {
            let actual = try body == .solar ? eph.nextSolarEclipse(after: time) : eph.nextLunarEclipse(after: time)
            #expect(actual == expected)
            time = try #require(actual).time
        }
    }
}
@Test func eclipseEnlargementPresence() throws {
    let eph = try eclipseKernel(), start = try eclipseEpoch(2016,8,17), end = try eclipseEpoch(2016,8,20)
    #expect(try eph.eclipses(from: start,through: end,body: .lunar).isEmpty)
    let other = try eph.eclipses(from: start,through: end,body: .lunar,options: EclipseOptions(shadowEnlargement: .chauvenet))
    #expect(other.count == 1 && other.first?.kind == .penumbral)
}
@Test func eclipseDeltaTLabelOnly() throws {
    let eph = try eclipseKernel(), start = try eclipseEpoch(2024), end = try eclipseEpoch(2025)
    let first = try eph.eclipses(from: start,through: end,deltaT: ConstantDeltaT(0))
    let second = try eph.eclipses(from: start,through: end,deltaT: ConstantDeltaT(300))
    #expect(first.map { $0.time.tt } == second.map { $0.time.tt })
    for (a,b) in zip(first,second) {
        let difference = Double(a.time.ut.dayNumber-b.time.ut.dayNumber)*86400+(a.time.ut.hour-b.time.ut.hour)*3600
        #expect(abs(difference-300) < 1e-6)
    }
}
@Test func eclipseInputAndCoverageErrors() throws {
    let eph = try eclipseKernel(), start = try eclipseEpoch(2024), end = try eclipseEpoch(2025)
    #expect(throws: EclipseError.self) { try eph.eclipses(from: end,through: start) }
    #expect(throws: EclipseError.self) { try eph.nextSolarEclipse(after: start,windowDays: -1) }
    for options in [EclipseOptions(sunRadiusKm: .nan),EclipseOptions(earthFlattening: 0.1),EclipseOptions(danjonFactor: .infinity),EclipseOptions(scanStepDays: 3),EclipseOptions(timeToleranceSeconds: 0)] {
        #expect(throws: EclipseError.self) { try eph.eclipses(from: start,through: end,options: options) }
    }
    #expect(throws: SPKError.self) { try eph.eclipses(from: eclipseEpoch(1980),through: eclipseEpoch(1981)) }
    #expect(throws: SPKError.self) { try eph.eclipses(from: eclipseEpoch(1990),through: eclipseEpoch(1991)) }
    #expect(try eph.eclipses(from: start,through: start).isEmpty)
    #expect(try eph.nextSolarEclipse(after: start,windowDays: 1) == nil)
}
@Test func eclipseScanStepStability() throws {
    let eph = try eclipseKernel(), start = try eclipseEpoch(2000), end = try eclipseEpoch(2001)
    let first = try eph.eclipses(from: start,through: end)
    let second = try eph.eclipses(from: start,through: end,options: EclipseOptions(scanStepDays: 0.25))
    #expect(first.map(\.kind) == second.map(\.kind))
    #expect(first.map(\.body) == second.map(\.body))
    for (a,b) in zip(first,second) { #expect(abs(a.time.tt.value-b.time.tt.value)*86400 <= 0.011) }
}
private final class EclipseScanResult: @unchecked Sendable { var value: Result<[Eclipse],any Error>? }
@Test func eclipseStepWhoseMultiplesRoundDownStillAdvances() throws {
    let eph = try eclipseKernel(), model = try ConstantDeltaT(0)
    let start = try Instant(ut: 2449958.4969290737,deltaT: model), end = try Instant(ut: 2450040.118416883,deltaT: model)
    let expected = try eph.eclipses(from: start,through: end,deltaT: model)
    #expect(expected.filter { $0.body == .solar }.count == 1)
    // Some k*step/step rounds to just below k here. A stalled scan ignores cancellation, so
    // it runs on its own thread and the test stops waiting for it at the time limit.
    let result = EclipseScanResult(), finished = DispatchSemaphore(value: 0)
    Thread.detachNewThread {
        result.value = Result { try eph.eclipses(from: start,through: end,options: EclipseOptions(scanStepDays: 0.8023039779527091),deltaT: model) }
        finished.signal()
    }
    guard finished.wait(timeout: .now()+60) == .success else {
        Issue.record("eclipse scan did not finish within 60 seconds")
        return
    }
    let values = try #require(result.value).get()
    #expect(values.map(\.body) == expected.map(\.body))
    #expect(values.map(\.kind) == expected.map(\.kind))
    for (a,b) in zip(values,expected) { #expect(abs(a.time.tt.value-b.time.tt.value)*86400 <= 0.011) }
}
@Test func instantPreservesSplitTT() throws {
    let date = try JulianDate(dayNumber: 2451545,hour: 12.123456789)
    #expect(try Instant(tt: date,deltaT: ConstantDeltaT(64.25)).tt == date)
    #expect(try Instant(tt: date).tt == date)
}


@Test func eclipseSharedVectorContract() throws {
    let eph = try eclipseKernel()
    let lines = try String(contentsOf: eclipseRootURL.appendingPathComponent("tests/vectors/eclipses-canon.jsonl"),encoding: .utf8)
    var checked = 0
    for line in lines.split(separator: "\n") {
        let row = try JSONSerialization.jsonObject(with: Data(line.utf8)) as! [String: Any]
        let input = row["input"] as! [String: Double]
        let first = input["after_ut_jd"]!, last = input["end_ut_jd"]!
        let year = try JulianDate(first).toCalendar().year
        // The complete CI enumeration is separate; these exercise the shared schema.
        guard [2000,2016,2023,2024].contains(year) else { continue }
        let body: EclipseBody = row["fn"] as! String == "solar_eclipse" ? .solar : .lunar
        let values = try eph.eclipses(from: Instant(ut: first,deltaT: ConstantDeltaT(0)),
                                      through: Instant(ut: last,deltaT: ConstantDeltaT(0)),body: body,deltaT: ConstantDeltaT(0))
        let expected = row["expect"] as! [String: Any]
        #expect(values.count == expected["count"] as! Int)
        for (value,target) in zip(values,expected["events"] as! [[String: Any]]) {
            let time = target["tt_jd"] as! [String: Any]
            let jd = try JulianDate(dayNumber: time["day_number"] as! Int,hour: time["hour"] as! Double)
            #expect(value.kind.rawValue == target["kind"] as! String)
            #expect(abs(value.time.tt.value-jd.value)*86400 <= 60)
        }
        checked += 1
    }
    #expect(checked == 8)
}
