// SPDX-License-Identifier: MIT
import Foundation
import CERFA

public enum TimeError: Error, Sendable, Equatable, CustomStringConvertible {
    case invalidModel(String)
    public var description: String {
        switch self { case .invalidModel(let message): return message }
    }
}

public protocol DeltaTModel: Sendable {
    /// TT minus UT1 in seconds.
    func seconds(atUT ut: JulianDate) throws -> Double
}

public struct ConstantDeltaT: DeltaTModel, Sendable {
    public let value: Double
    public init(_ value: Double) throws {
        guard value.isFinite else { throw TimeError.invalidModel("constant Delta T must be finite seconds") }
        self.value = value
    }
    public func seconds(atUT ut: JulianDate) -> Double { value }
}

public enum ExtrapolationJoin: String, Sendable, Codable {
    case matchValueAndRate = "match_value_and_rate"
    case matchEndpoint = "match_endpoint"
    case publishedUnshifted = "published_unshifted"
}

public enum DeltaTRegime: String, Sendable, Codable {
    case ancientExtrapolation = "ancient_extrapolation"
    case historicalSpline = "historical_spline"
    case observed
    case futureExtrapolation = "future_extrapolation"
}

private func deltaTParabola(_ year: Double) -> Double {
    let centuries = (year - 1825.0) / 100.0
    return -320.0 + (32.5 * centuries) * centuries
}

private func deltaTParabolaRate(_ year: Double) -> Double {
    return (2.0 * 32.5) * (year - 1825.0) / 10000.0
}

/// Gap to the parabola after `elapsed` years; matches value and rate at zero, then closes.
/// The unusual part of the rate fades over 20 years and the rest over 1000; see docs/TIME.md.
func deltaTRemainingGap(_ gap: Double, _ gapRate: Double, _ elapsed: Double) -> Double {
    let fading = (gapRate + gap / 1000.0) / (1.0 / 1000.0 - 1.0 / 20.0)
    return (gap - fading) * exp(-elapsed / 1000.0) + fading * exp(-elapsed / 20.0)
}

/// Historical cubic spline, observed monthly table and long-term parabola.
/// The future value-and-rate join and the endpoint offsets are project conventions; see docs/TIME.md.
public struct DefaultDeltaT: DeltaTModel, Sendable {
    public let extrapolationJoin: ExtrapolationJoin
    public let observationStart: JulianDate

    public init(extrapolationJoin: ExtrapolationJoin = .matchValueAndRate,
                observationStart: JulianDate? = nil) throws {
        let first = try JulianDate(dayNumber: DeltaTData.observed[0].0)
        let start = observationStart ?? first
        let end = try CalendarDate(year: 2019, month: 1, day: 1).toJulianDate()
        guard (start.dayNumber, start.hour) >= (first.dayNumber, first.hour)
                && (start.dayNumber, start.hour) <= (end.dayNumber, end.hour) else {
            throw TimeError.invalidModel("observation handoff must be from 1973-02-01 through 2019-01-01")
        }
        self.extrapolationJoin = extrapolationJoin
        self.observationStart = start
    }

    public func regime(atUT ut: JulianDate) throws -> DeltaTRegime {
        let year = try ut.decimalYear()
        if year < -720.0 { return .ancientExtrapolation }
        if (ut.dayNumber, ut.hour) < (observationStart.dayNumber, observationStart.hour) { return .historicalSpline }
        let lastDay = DeltaTData.observed[DeltaTData.observed.count - 1].0
        if ut.dayNumber < lastDay || (ut.dayNumber == lastDay && ut.hour == 0.0) { return .observed }
        return .futureExtrapolation
    }

    public func seconds(atUT ut: JulianDate) throws -> Double {
        let year = try ut.decimalYear()
        switch try regime(atUT: ut) {
        case .ancientExtrapolation:
            var value = deltaTParabola(year)
            if extrapolationJoin != .publishedUnshifted {
                value = value + (DeltaTData.spline[0][2] - deltaTParabola(DeltaTData.spline[0][0]))
            }
            return value
        case .historicalSpline:
            var low = 0
            var high = DeltaTData.spline.count
            while high - low > 1 {
                let middle = (low + high) / 2
                if DeltaTData.spline[middle][0] <= year { low = middle } else { high = middle }
            }
            let row = DeltaTData.spline[low]
            let t = (year - row[0]) / (row[1] - row[0])
            return ((row[5] * t + row[4]) * t + row[3]) * t + row[2]
        case .observed:
            var low = 0
            var high = DeltaTData.observed.count
            while high - low > 1 {
                let middle = (low + high) / 2
                if DeltaTData.observed[middle].0 <= ut.dayNumber { low = middle } else { high = middle }
            }
            let (day, value) = DeltaTData.observed[low]
            if low == DeltaTData.observed.count - 1 { return value }
            let (nextDay, nextValue) = DeltaTData.observed[low + 1]
            let elapsed = Double(ut.dayNumber - day) + ut.hour / 24.0
            let fraction = elapsed / Double(nextDay - day)
            return value + fraction * (nextValue - value)
        case .futureExtrapolation:
            var value = deltaTParabola(year)
            if extrapolationJoin == .matchEndpoint {
                let (lastDay, lastValue) = DeltaTData.observed[DeltaTData.observed.count - 1]
                let lastYear = try JulianDate(dayNumber: lastDay).decimalYear()
                value = value + (lastValue - deltaTParabola(lastYear))
            } else if extrapolationJoin == .matchValueAndRate {
                let (lastDay, lastValue) = DeltaTData.observed[DeltaTData.observed.count - 1]
                let (priorDay, priorValue) = DeltaTData.observed[DeltaTData.observed.count - 13]
                let lastYear = try JulianDate(dayNumber: lastDay).decimalYear()
                let priorYear = try JulianDate(dayNumber: priorDay).decimalYear()
                let rate = (lastValue - priorValue) / (lastYear - priorYear)
                let gap = lastValue - deltaTParabola(lastYear)
                let gapRate = rate - deltaTParabolaRate(lastYear)
                value = value + deltaTRemainingGap(gap, gapRate, year - lastYear)
            }
            return value
        }
    }
}

public struct Instant: Sendable, Equatable {
    public let ut: JulianDate
    public let tt: JulianDate
    public let tdb: JulianDate
    public let deltaTSeconds: Double
    public let tdbMinusTTSeconds: Double

    public init(ut: JulianDate, deltaT: (any DeltaTModel)? = nil) throws {
        let model: any DeltaTModel
        if let deltaT { model = deltaT } else { model = try DefaultDeltaT() }
        let seconds = try model.seconds(atUT: ut)
        guard seconds.isFinite else { throw TimeError.invalidModel("Delta T model returned non-finite seconds") }
        let tt = try ut.addingSeconds(seconds)
        let (first, second) = tt.parts
        let offset = eraDtdb(first, second, ut.hour / 24.0, 0.0, 0.0, 0.0)
        guard offset.isFinite else { throw TimeError.invalidModel("ERFA returned a non-finite TDB-TT offset") }
        self.ut = ut
        self.tt = tt
        self.tdb = try tt.addingSeconds(offset)
        self.deltaTSeconds = seconds
        self.tdbMinusTTSeconds = offset
    }

    public init(ut: Double, deltaT: (any DeltaTModel)? = nil) throws {
        try self.init(ut: JulianDate(ut), deltaT: deltaT)
    }

    public init(year: Int, month: Int, day: Int, hour: Double = 0,
                calendar: CalendarSystem = .gregorian, deltaT: (any DeltaTModel)? = nil) throws {
        try self.init(ut: CalendarDate(year: year, month: month, day: day, hour: hour, calendar: calendar).toJulianDate(), deltaT: deltaT)
    }
}


extension Instant {
    /// Invert the UT1 model while preserving the supplied split TT exactly.
    public init(tt: JulianDate, deltaT: (any DeltaTModel)? = nil) throws {
        let model: any DeltaTModel = try deltaT ?? DefaultDeltaT()
        var ut = tt
        for _ in 0..<12 {
            let seconds = try model.seconds(atUT: ut)
            let revised = try tt.addingSeconds(-seconds)
            let error = Double(revised.dayNumber-ut.dayNumber)*86400.0+(revised.hour-ut.hour)*3600.0
            ut = revised
            if abs(error) <= 1e-6 {
                let value = try Instant(ut: ut,deltaT: model)
                let (first,second) = tt.parts
                let offset = eraDtdb(first,second,ut.hour/24.0,0.0,0.0,0.0)
                self.ut = ut; self.tt = tt
                self.tdb = try tt.addingSeconds(offset)
                self.deltaTSeconds = value.deltaTSeconds
                self.tdbMinusTTSeconds = offset
                return
            }
        }
        throw TimeError.invalidModel("TT to UT1 inversion did not converge within 12 iterations")
    }
}
