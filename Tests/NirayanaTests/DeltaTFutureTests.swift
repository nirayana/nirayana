// SPDX-License-Identifier: MIT
import Foundation
import Testing
@testable import Nirayana

/// Structural checks for the future Delta T join `matchValueAndRate`.
/// These verify mathematical invariants of the specification: continuity at
/// the last observation, the closing-gap formula, regime agreement and
/// UT/TT round trips. They are structural checks, not independent accuracy
/// claims about future Delta T.

// The last two rows of docs/data/deltat-observed.txt, 12 monthly rows apart.
private let lastDay = 2461132      // 2026-04-01
private let lastValue = 69.1330
private let yearAgoDay = 2460767  // 2025-04-01
private let yearAgoValue = 69.1471

private func parabola(_ year: Double) -> Double {
    let centuries = (year - 1825.0) / 100.0
    return -320.0 + (32.5 * centuries) * centuries
}

private func parabolaRate(_ year: Double) -> Double {
    2.0 * 32.5 * (year - 1825.0) / 10000.0
}

private func specDeltaT(_ year: Double) throws -> Double {
    let y0 = try JulianDate(dayNumber: lastDay).decimalYear()
    let y1 = try JulianDate(dayNumber: yearAgoDay).decimalYear()
    let rate = (lastValue - yearAgoValue) / (y0 - y1)
    let gap = lastValue - parabola(y0)
    let gapRate = rate - parabolaRate(y0)
    let fading = (gapRate + gap / 1000.0) / (1.0 / 1000.0 - 1.0 / 20.0)
    return parabola(year) + (gap - fading) * exp((y0 - year) / 1000.0) + fading * exp((y0 - year) / 20.0)
}

@Test func matchValueAndRateIsTheDefault() throws {
    let model = try DefaultDeltaT()
    #expect(model.extrapolationJoin == .matchValueAndRate)
    #expect(model.extrapolationJoin.rawValue == "match_value_and_rate")
    #expect(ExtrapolationJoin.matchValueAndRate.rawValue == "match_value_and_rate")
    #expect(try DefaultDeltaT(extrapolationJoin: .matchValueAndRate).extrapolationJoin == .matchValueAndRate)
}

@Test func valueAndRateContinuityAtLastObservation() throws {
    let model = try DefaultDeltaT()
    let endpoint = try CalendarDate(year: 2026, month: 4, day: 1).toJulianDate()
    #expect(endpoint.dayNumber == lastDay)
    let at = try model.seconds(atUT: endpoint)
    #expect(at == lastValue)
    let justAfter = try endpoint.addingSeconds(1.0)
    #expect(try model.regime(atUT: justAfter) == .futureExtrapolation)
    #expect(try abs(model.seconds(atUT: justAfter) - at) < 1e-6)
    let y0 = try JulianDate(dayNumber: lastDay).decimalYear()
    let y1 = try JulianDate(dayNumber: yearAgoDay).decimalYear()
    let observedRate = (lastValue - yearAgoValue) / (y0 - y1)
    let a = try endpoint.addingSeconds(86400.0)
    let b = try endpoint.addingSeconds(2.0 * 86400.0)
    let finiteDifference = try (model.seconds(atUT: b) - model.seconds(atUT: a)) / (b.decimalYear() - a.decimalYear())
    #expect(abs(finiteDifference - observedRate) < 1e-3)
    #expect(abs(finiteDifference - parabolaRate(y0)) > 1.0)
}

@Test func futureFormulaMatchesSpecification() throws {
    let model = try DefaultDeltaT()
    for (year, month, day) in [(2027, 1, 1), (2030, 1, 1), (2050, 6, 15), (2100, 1, 1), (2500, 1, 1)] {
        let ut = try CalendarDate(year: year, month: month, day: day).toJulianDate()
        #expect(try model.regime(atUT: ut) == .futureExtrapolation)
        let yearValue = try ut.decimalYear()
        #expect(try abs(model.seconds(atUT: ut) - specDeltaT(yearValue)) < 1e-9)
    }
}

@Test func gapToPublishedParabolaDecaysMonotonically() throws {
    let model = try DefaultDeltaT()
    let raw = try DefaultDeltaT(extrapolationJoin: .publishedUnshifted)
    var previous = Double.infinity
    for year in [2030, 2100, 2500, 3000, 5000, 9000] {
        let ut = try CalendarDate(year: year, month: 1, day: 1).toJulianDate()
        let difference = try abs(model.seconds(atUT: ut) - raw.seconds(atUT: ut))
        #expect(difference < previous)
        previous = difference
    }
    #expect(previous < 1.0)
}

@Test func gapClosesWhateverTheObservedRate() {
    // A rate faster than the parabola's must not make the gap grow without limit.
    for (gap, gapRate) in [(257.5, -1.32), (257.5, 0.7), (-40.0, -0.9), (-40.0, 0.9), (0.0, 1.0)] {
        #expect(abs(deltaTRemainingGap(gap, gapRate, 0) - gap) < 1e-12)
        let step = 1e-4
        let slope = (deltaTRemainingGap(gap, gapRate, step) - deltaTRemainingGap(gap, gapRate, -step)) / (2.0 * step)
        #expect(abs(slope - gapRate) < 1e-6)
        let bound = abs(gap) + 25.0 * (abs(gapRate) + abs(gap) / 1000.0)
        #expect(stride(from: 0.0, to: 5000.0, by: 10.0).allSatisfy { abs(deltaTRemainingGap(gap, gapRate, $0)) <= bound })
        #expect(abs(deltaTRemainingGap(gap, gapRate, 20000)) < 1e-5)
    }
}

@Test func legacyJoinsKeepTheirFormulas() throws {
    let y0 = try JulianDate(dayNumber: lastDay).decimalYear()
    for (year, month, day) in [(2027, 1, 1), (2200, 6, 15), (2500, 1, 1)] {
        let ut = try CalendarDate(year: year, month: month, day: day).toJulianDate()
        let yearValue = try ut.decimalYear()
        let endpoint = try DefaultDeltaT(extrapolationJoin: .matchEndpoint)
        let unshifted = try DefaultDeltaT(extrapolationJoin: .publishedUnshifted)
        #expect(try unshifted.seconds(atUT: ut) == parabola(yearValue))
        #expect(try endpoint.seconds(atUT: ut) == parabola(yearValue) + (lastValue - parabola(y0)))
    }
}

@Test func ancientLegacyJoinsKeepTheirFormulas() throws {
    let ut = try CalendarDate(year: -1000, month: 1, day: 1).toJulianDate()
    let endpoint = try DefaultDeltaT(extrapolationJoin: .matchEndpoint)
    #expect(try endpoint.seconds(atUT: ut) == parabola(ut.decimalYear()) + (20371.848 - parabola(-720.0)))
    let unshifted = try DefaultDeltaT(extrapolationJoin: .publishedUnshifted)
    #expect(try unshifted.seconds(atUT: ut) == parabola(ut.decimalYear()))
}

@Test func lastSupportedYearIsThePublishedParabola() throws {
    let ut = try CalendarDate(year: 1_000_000, month: 1, day: 1).toJulianDate()
    #expect(try DefaultDeltaT().seconds(atUT: ut) == parabola(ut.decimalYear()))
}

@Test func allJoinsAgreeInHistoricalAndObservedRegimes() throws {
    let joins: [ExtrapolationJoin] = [.matchValueAndRate, .matchEndpoint, .publishedUnshifted]
    for (year, month, day) in [(-720, 1, 1), (1800, 6, 15), (2000, 1, 1), (2010, 7, 4), (2026, 4, 1)] {
        let ut = try CalendarDate(year: year, month: month, day: day).toJulianDate()
        let values = try joins.map { try DefaultDeltaT(extrapolationJoin: $0).seconds(atUT: ut) }
        #expect(values[0] == values[1] && values[1] == values[2])
    }
}

@Test func newJoinMatchesEndpointBeforeMinus720() throws {
    for (year, month, day) in [(-1000, 1, 1), (-800, 6, 15), (-721, 12, 31)] {
        let ut = try CalendarDate(year: year, month: month, day: day).toJulianDate()
        #expect(try DefaultDeltaT().regime(atUT: ut) == .ancientExtrapolation)
        let newValue = try DefaultDeltaT().seconds(atUT: ut)
        let endpointValue = try DefaultDeltaT(extrapolationJoin: .matchEndpoint).seconds(atUT: ut)
        #expect(newValue == endpointValue)
    }
}

@Test func futureInstantRoundTripsThroughTT() throws {
    for (year, month, day, hour) in [(2026, 4, 1, 0.0), (2030, 1, 1, 0.0), (2200, 6, 15, 12.0), (2500, 3, 1, 6.5), (3500, 1, 1, 18.0)] {
        let instant = try Instant(year: year, month: month, day: day, hour: hour)
        let recovered = try Instant(tt: instant.tt)
        #expect(recovered.tt == instant.tt)
        #expect(abs(recovered.deltaTSeconds - instant.deltaTSeconds) < 1e-6)
        let drift = Double(recovered.ut.dayNumber - instant.ut.dayNumber) * 86400.0 + (recovered.ut.hour - instant.ut.hour) * 3600.0
        #expect(abs(drift) < 1e-5)
    }
}

@Test func deltaTIn2030StaysNearLastObservation() throws {
    let ut = try CalendarDate(year: 2030, month: 1, day: 1).toJulianDate()
    #expect(try abs(DefaultDeltaT().seconds(atUT: ut) - lastValue) < 1.0)
}
