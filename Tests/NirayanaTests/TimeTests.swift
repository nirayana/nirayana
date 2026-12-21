// SPDX-License-Identifier: MIT
import Testing
@testable import Nirayana

@Test func constantTimeOverridePreservesSplitPrecision() throws {
    let ut = try CalendarDate(year: 2000, month: 1, day: 1, hour: 12.123456789).toJulianDate()
    let instant = try Instant(ut: ut, deltaT: ConstantDeltaT(100.0))
    #expect(instant.ut == ut)
    #expect(instant.deltaTSeconds == 100.0)
    #expect(abs((instant.tt.hour - ut.hour) * 3600.0 - 100.0) < 1e-10)
    #expect(try instant.tdb == instant.tt.addingSeconds(instant.tdbMinusTTSeconds))
    #expect(abs(instant.tdbMinusTTSeconds) > 0.0 && abs(instant.tdbMinusTTSeconds) < 0.002)
}

@Test func scalarAndCalendarInstantsAgree() throws {
    let direct = try Instant(year: 2000, month: 1, day: 1, hour: 12, deltaT: ConstantDeltaT(0.0))
    let scalar = try Instant(ut: direct.ut.value, deltaT: ConstantDeltaT(0.0))
    #expect(direct == scalar)
}

@Test func timeRegimesAreExplicit() throws {
    let model = try DefaultDeltaT()
    let cases: [(Int, DeltaTRegime)] = [(-1000, .ancientExtrapolation), (1800, .historicalSpline), (2000, .observed), (2200, .futureExtrapolation)]
    for (year, regime) in cases {
        let ut = try CalendarDate(year: year, month: 1, day: 1).toJulianDate()
        #expect(try model.regime(atUT: ut) == regime)
        #expect(try model.seconds(atUT: ut).isFinite)
    }
}

@Test func matchedExtrapolationIsContinuousAtEndpoints() throws {
    let model = try DefaultDeltaT()
    for (year, month) in [(-720, 1), (2026, 4)] {
        let endpoint = try CalendarDate(year: year, month: month, day: 1).toJulianDate()
        let at = try model.seconds(atUT: endpoint)
        #expect(try abs(model.seconds(atUT: endpoint.addingSeconds(-1.0)) - at) < 0.001)
        #expect(try abs(model.seconds(atUT: endpoint.addingSeconds(1.0)) - at) < 0.001)
    }
}

@Test func timeConventionsAreEffective() throws {
    let date = try CalendarDate(year: 2200, month: 1, day: 1).toJulianDate()
    let shifted = try DefaultDeltaT().seconds(atUT: date)
    let raw = try DefaultDeltaT(extrapolationJoin: .publishedUnshifted).seconds(atUT: date)
    #expect(shifted != raw)
    let later = try DefaultDeltaT(observationStart: CalendarDate(year: 2010, month: 1, day: 1).toJulianDate())
    let earlier = try CalendarDate(year: 2000, month: 1, day: 1).toJulianDate()
    #expect(try later.regime(atUT: earlier) == .historicalSpline)
    #expect(try later.seconds(atUT: earlier) != DefaultDeltaT().seconds(atUT: earlier))
    #expect(throws: TimeError.self) {
        try DefaultDeltaT(observationStart: CalendarDate(year: 2020, month: 1, day: 1).toJulianDate())
    }
}

@Test func observedTimeInterpolationIsLinear() throws {
    let model = try DefaultDeltaT()
    let start = try CalendarDate(year: 2000, month: 1, day: 1).toJulianDate()
    let finish = try CalendarDate(year: 2000, month: 2, day: 1).toJulianDate()
    let middle = try start.addingSeconds(Double(finish.dayNumber - start.dayNumber) * 43200.0)
    #expect(try model.seconds(atUT: middle) == (model.seconds(atUT: start) + model.seconds(atUT: finish)) / 2.0)
}

private struct InvalidTimeModel: DeltaTModel {
    func seconds(atUT ut: JulianDate) -> Double { .nan }
}

@Test func nonfiniteTimeModelsFail() throws {
    #expect(throws: TimeError.self) { try ConstantDeltaT(.infinity) }
    let date = try CalendarDate(year: 2000, month: 1, day: 1).toJulianDate()
    #expect(throws: TimeError.self) { try Instant(ut: date, deltaT: InvalidTimeModel()) }
    let normalized = try date.addingSeconds(-1e-13)
    #expect(normalized.hour >= 0.0 && normalized.hour < 24.0)
}

@Test func observationHandoffUsesSplitPrecision() throws {
    let first = try CalendarDate(year: 1973, month: 2, day: 1).toJulianDate()
    let before = try JulianDate(dayNumber: first.dayNumber - 1, hour: 24.0.nextDown)
    #expect(before.value == first.value)
    #expect(try DefaultDeltaT().regime(atUT: before) == .historicalSpline)
    #expect(try DefaultDeltaT().regime(atUT: first) == .observed)
}
