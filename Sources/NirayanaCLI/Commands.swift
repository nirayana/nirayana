// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

private struct ZodiacChoice {
    let zodiac: Zodiac
    let summary: ZodiacJSON

    init(_ name: String?, at instant: Instant) throws {
        guard let name, name != "tropical" else {
            zodiac = .tropical
            summary = ZodiacJSON(name: "tropical", ayanamsa_degrees: 0, convention: nil, provenance: nil)
            return
        }
        guard let known = AyanamsaName(rawValue: name) else {
            let names = AyanamsaName.allCases.map(\.rawValue).joined(separator: ", ")
            throw CLIError.usage("unknown ayanamsa '\(name)'; choose from \(names)")
        }
        let definition = try Ayanamsa(known, anchorMode: .referenceJ2000)
        let convention = SiderealConvention.meanEquinox
        zodiac = .sidereal(definition, convention: convention)
        summary = ZodiacJSON(name: name, ayanamsa_degrees: definition.degrees(at: instant),
                             convention: convention.rawValue, provenance: definition.provenance)
    }
}

private struct ZodiacJSON: Encodable {
    let name: String
    let ayanamsa_degrees: Double
    let convention, provenance: String?

    var lines: [[String]] {
        guard let provenance else { return [["Zodiac", "tropical"]] }
        return [["Zodiac", "sidereal, \(name) ayanamsa \(fixed(ayanamsa_degrees, 6))°"], ["", "\(name) is \(provenance)"]]
    }
}

private struct PlaceJSON: Encodable {
    let latitude, longitude: Double
    var line: [String] { ["Place", "latitude \(latitude)°, longitude \(longitude)° (east positive)"] }
}

private func timeLine(_ label: String, _ instant: Instant, _ offset: ClockOffset) throws -> [String] {
    let ut = try clockText(instant.ut) + " UT1"
    if offset.seconds == 0 { return [label, ut] }
    return [label, try clockText(instant.ut, offsetSeconds: offset.seconds) + " at \(offset.label), \(ut)"]
}

/// Opens --kernel, or the cached DE440s, falling back to cached full DE440 for dates DE440s lacks.
/// Cached files are checked against their pins; a --kernel file has none and is opened as given.
private func withEphemeris<Result>(_ arguments: Arguments, _ context: Context,
                                   _ body: (Ephemeris) throws -> Result) throws -> (Result, String) {
    func compute(_ file: URL) throws -> (Result, String) { (try body(Ephemeris(url: file)), file.path) }
    if let path = arguments["--kernel"] {
        guard FileManager.default.fileExists(atPath: path) else { throw CLIError.missingData("no file at --kernel \(path)") }
        return try compute(URL(fileURLWithPath: path))
    }
    let store = context.store
    if let file = try store.verified(store.small) {
        do { return try compute(file) }
        catch let error as SPKError where error.isCoverage {
            guard store.has(store.full) else {
                throw CLIError.outsideCoverage("\(error.description)\nFull DE440 covers 1550 to 2649; get it with: nirayana fetch-data --full")
            }
        }
    }
    if let file = try store.verified(store.full) { return try compute(file) }
    throw CLIError.missingData("""
        planetary data is not installed (looked in \(store.folder.path))
        Get DE440s, 33 MB from JPL, with: nirayana fetch-data
        Or pass a file you already have: --kernel /path/to/de440s.bsp
        """)
}

extension SPKError {
    var isCoverage: Bool {
        switch self { case .coverage, .kernelCoverage: return true; default: return false }
    }
}

func positions(_ arguments: Arguments, _ context: Context) throws -> String {
    struct Row: Encodable {
        let body: String
        let longitude, latitude, distance_au, longitude_speed, latitude_speed, distance_speed: Double
    }
    struct Report: Encodable {
        let time: TimeJSON, time_note: String, zodiac: ZodiacJSON, kernel: String, positions: [Row]
    }
    try arguments.requireOperands([])
    let moment = try Moment(arguments, now: context.now)
    let instant = try Instant(ut: moment.ut)
    let choice = try ZodiacChoice(arguments["--ayanamsa"], at: instant)
    let (found, kernel) = try withEphemeris(arguments, context) {
        try $0.positions(Body.allCases, at: instant, zodiac: choice.zodiac)
    }
    if arguments.has("--json") {
        let rows = zip(Body.allCases, found).map { body, p in
            Row(body: body.rawValue, longitude: p.longitude, latitude: p.latitude, distance_au: p.distance,
                longitude_speed: p.longitudeSpeed, latitude_speed: p.latitudeSpeed, distance_speed: p.distanceSpeed)
        }
        return try json(Report(time: TimeJSON(instant, moment.offset), time_note: timeNote, zodiac: choice.summary,
                               kernel: kernel, positions: rows))
    }
    let head = [try timeLine("Time", instant, moment.offset)] + choice.summary.lines + [["Data", kernel]]
    let rows = zip(Body.allCases, found).map { body, p in
        [body.rawValue.replacingOccurrences(of: "_", with: " "), fixed(p.longitude, 6), signText(p.longitude),
         fixed(p.latitude, 6), body == .meanNode || body == .trueNode ? "-" : fixed(p.distance, 8), fixed(p.longitudeSpeed, 6)]
    }
    return """
        Geocentric apparent ecliptic positions
        \(table(head))

        \(table([["Body", "Longitude °", "Sign", "Latitude °", "Distance au", "Speed °/day"]] + rows, right: [1, 3, 4, 5]))

        \(timeNote)
        """
}

func angles(_ arguments: Arguments, _ context: Context) throws -> String {
    struct Report: Encodable {
        let time: TimeJSON, time_note: String, zodiac: ZodiacJSON, place: PlaceJSON
        let ascendant, mc, armc: Double
        let whole_sign_cusps: [Double]
    }
    try arguments.requireOperands([])
    let place = PlaceJSON(latitude: try arguments.requiredNumber("--lat"), longitude: try arguments.requiredNumber("--lon"))
    let moment = try Moment(arguments, now: context.now)
    let instant = try Instant(ut: moment.ut)
    let choice = try ZodiacChoice(arguments["--ayanamsa"], at: instant)
    let found = try instant.angles(latitude: place.latitude, longitude: place.longitude, zodiac: choice.zodiac)
    if arguments.has("--json") {
        return try json(Report(time: TimeJSON(instant, moment.offset), time_note: timeNote, zodiac: choice.summary, place: place,
                               ascendant: found.ascendant, mc: found.mc, armc: found.armc, whole_sign_cusps: found.wholeSignCusps))
    }
    let head = [try timeLine("Time", instant, moment.offset), place.line] + choice.summary.lines
    let rows = [["ascendant", fixed(found.ascendant, 6), signText(found.ascendant)],
                ["midheaven", fixed(found.mc, 6), signText(found.mc)],
                ["ARMC", fixed(found.armc, 6), ""]]
        + found.wholeSignCusps.enumerated().map { ["house \($0 + 1)", fixed($1, 6), signText($1)] }
    return """
        Chart angles and whole-sign houses
        \(table(head))

        \(table([["Point", "Longitude °", "Sign"]] + rows, right: [1]))

        \(timeNote)
        """
}

func riseOrSet(_ event: String, _ arguments: Arguments, _ context: Context) throws -> String {
    struct Report: Encodable {
        let body, event, status: String
        let reason: String?
        let time: TimeJSON?
        let search_start: TimeJSON, time_note: String, place: PlaceJSON, conventions: String, kernel: String
    }
    try arguments.requireOperands(["sun or moon"])
    let name = arguments.operands[0]
    guard let body = Body(rawValue: name), body == .sun || body == .moon else {
        throw CLIError.usage("\(event) works for sun or moon, not '\(name)'")
    }
    let place = PlaceJSON(latitude: try arguments.requiredNumber("--lat"), longitude: try arguments.requiredNumber("--lon"))
    let observer = try Observer(latitude: place.latitude, longitude: place.longitude)
    let moment = try Moment(arguments, now: context.now)
    let start = try Instant(ut: moment.ut)
    let options = EventOptions()
    let (found, kernel) = try withEphemeris(arguments, context) {
        event == "rise" ? try $0.nextRise(body, after: start, at: observer, options: options)
                        : try $0.nextSet(body, after: start, at: observer, options: options)
    }
    let conventions = "upper limb, Bennett refraction at \(fixed(options.pressureHpa, 0)) hPa and "
        + "\(fixed(options.temperatureC, 0)) °C, level horizon at sea level"
    let result: (status: String, reason: String?, time: Instant?, text: String)
    switch found {
    case .event(let time): result = ("event", nil, time, "")
    case .alwaysAbove: result = ("always_above", nil, nil, "none: the \(name) stays above the horizon for the whole 24 hours")
    case .alwaysBelow: result = ("always_below", nil, nil, "none: the \(name) stays below the horizon for the whole 24 hours")
    case .noEvent(let reason):
        result = ("no_event", reason.rawValue, nil, reason == .tangency
            ? "none: the \(name) only touches the horizon in these 24 hours"
            : "none: the \(name) \(event == "rise" ? "sets but does not rise" : "rises but does not set") in these 24 hours")
    }
    if arguments.has("--json") {
        return try json(Report(body: name, event: event, status: result.status, reason: result.reason,
                               time: result.time.map { try TimeJSON($0, moment.offset) },
                               search_start: TimeJSON(start, moment.offset), time_note: timeNote, place: place,
                               conventions: conventions, kernel: kernel))
    }
    let outcome = try result.time.map { try timeLine(event == "rise" ? "Rise" : "Set", $0, moment.offset) }
        ?? [event == "rise" ? "Rise" : "Set", result.text]
    return """
        Next \(name)\(event) within 24 hours
        \(table([try timeLine("From", start, moment.offset), place.line, ["Model", conventions], ["Data", kernel], outcome]))

        \(timeNote)
        """
}

func eclipses(_ arguments: Arguments, _ context: Context) throws -> String {
    struct Row: Encodable { let body, kind: String, greatest: TimeJSON }
    struct Report: Encodable { let year: Int, time_note: String, kernel: String, eclipses: [Row] }
    try arguments.requireOperands(["year"])
    guard arguments.operands[0].count == 4, let year = Int(arguments.operands[0]), year > 0 else {
        throw CLIError.usage("year must look like 2027, not '\(arguments.operands[0])'")
    }
    let offset = try ClockOffset(arguments["--utc-offset"])
    func newYear(_ year: Int) throws -> Instant {
        try Instant(ut: CalendarDate(year: year, month: 1, day: 1).toJulianDate().addingSeconds(-Double(offset.seconds)))
    }
    let start = try newYear(year), end = try newYear(year + 1)
    let (found, kernel) = try withEphemeris(arguments, context) { try $0.eclipses(from: start, through: end) }
    if arguments.has("--json") {
        let rows = try found.map { Row(body: $0.body.rawValue, kind: $0.kind.rawValue, greatest: try TimeJSON($0.time, offset)) }
        return try json(Report(year: year, time_note: timeNote, kernel: kernel, eclipses: rows))
    }
    let rows = try found.map { [try clockText($0.time.ut, offsetSeconds: offset.seconds), $0.body.rawValue, $0.kind.rawValue] }
    let zone = offset.seconds == 0 ? "UT1" : "at \(offset.label)"
    return """
        Eclipses in \(year), worldwide; not a guide to what is visible from one place
        \(table([["Data", kernel]]))

        \(table([["Greatest eclipse \(zone)", "Body", "Type"]] + rows))

        \(timeNote)
        """
}

func fetchData(_ arguments: Arguments, _ context: Context) throws -> String {
    struct Report: Encodable { let path: String, size: Int, sha256: String }
    try arguments.requireOperands([])
    let store = context.store, pin = arguments.has("--full") ? store.full : store.small
    let file = try store.fetch(pin, report: context.err)
    return arguments.has("--json") ? try json(Report(path: file.path, size: pin.size, sha256: pin.sha256)) : file.path
}
