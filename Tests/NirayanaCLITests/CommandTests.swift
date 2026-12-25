// SPDX-License-Identifier: MIT
import Foundation
import Nirayana
import Testing
@testable import NirayanaCLI

private let repository = URL(fileURLWithPath: #filePath)
    .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
/// Committed subset covering 1990 to 2030.
private let kernel = repository.appendingPathComponent("tests/data/de440-test.bsp")

private final class Messages: @unchecked Sendable {
    private let lock = NSLock()
    private var lines: [String] = []
    func add(_ line: String) { lock.withLock { lines.append(line) } }
    var text: String { lock.withLock { lines.joined(separator: "\n") } }
}

private struct Outcome { let code: Int32, out, err: String }

private func emptyStore() -> KernelStore {
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("nirayana-cli-\(UUID().uuidString)")
    return KernelStore(environment: ["XDG_CACHE_HOME": folder.path])
}

/// A cache holding the committed subset under both names, with pins to match.
private func filledStore() throws -> KernelStore {
    var store = emptyStore()
    let size = try Data(contentsOf: kernel).count, hash = try KernelStore.sha256(kernel)
    store.small = KernelPin(name: KernelPin.small.name, size: size, sha256: hash)
    store.full = KernelPin(name: KernelPin.full.name, size: size, sha256: hash)
    try FileManager.default.createDirectory(at: store.folder, withIntermediateDirectories: true)
    for pin in [store.small, store.full] { try FileManager.default.copyItem(at: kernel, to: store.path(pin)) }
    return store
}

private func discard(_ store: KernelStore) { try? FileManager.default.removeItem(at: store.folder.deletingLastPathComponent()) }

private func cli(_ words: [String], store: KernelStore = emptyStore(), now: Date = Date(timeIntervalSince1970: 1_000_000_000)) -> Outcome {
    let out = Messages(), err = Messages()
    let code = run(words, Context(store: store, now: now, out: out.add, err: err.add))
    return Outcome(code: code, out: out.text, err: err.text)
}

private func cli(_ line: String) -> Outcome { cli(line.split(separator: " ").map(String.init)) }

/// JSONSerialization can lose the last bit of a number; JSONDecoder reads them exactly.
private struct AnyJSON: Decodable {
    let value: Any
    init(from decoder: any Decoder) throws {
        let container = try decoder.singleValueContainer()
        if let number = try? container.decode(Double.self) { value = number }
        else if let text = try? container.decode(String.self) { value = text }
        else if let list = try? container.decode([AnyJSON].self) { value = list.map(\.value) }
        else { value = try container.decode([String: AnyJSON].self).mapValues(\.value) }
    }
}

private func object(_ outcome: Outcome) throws -> [String: Any] {
    try #require(try JSONDecoder().decode(AnyJSON.self, from: Data(outcome.out.utf8)).value as? [String: Any])
}

private func number(_ value: Any?) throws -> Double { try #require(value as? Double) }

// MARK: Parsing

@Test(arguments: [
    ("", 2), ("nonsense", 2), ("positions extra", 2), ("positions --nope", 2), ("positions --date", 2),
    ("positions --json=yes", 2), ("positions --json --json", 2), ("positions --date 2026-12-25 --date 2026-12-25", 2),
    ("positions --date 2026-13-01", 2), ("positions --date 2025-02-29", 2), ("positions --date 25-12-2026", 2),
    ("positions --time 10:00", 2), ("positions --date 2026-12-25 --time 24:00", 2),
    ("positions --date 2026-12-25 --time 10:00:60", 2), ("positions --date 2026-12-25 --utc-offset 5.5", 2),
    ("positions --ayanamsa unknown", 2), ("angles --lat 10", 2), ("angles --lat ten --lon 0", 2),
    ("angles --lat nan --lon 0", 2), ("angles --lat 95 --lon 0", 2), ("angles --lat 90 --lon 0", 1),
    ("angles --kernel x --lat 1 --lon 1", 2), ("rise --lat 1 --lon 1", 2), ("rise mars --lat 1 --lon 1", 2),
    ("eclipses", 2), ("eclipses soon", 2), ("eclipses 2027 2028", 2),
    ("positions", 3), ("rise sun --lat 1 --lon 1", 3), ("eclipses 2027", 3), ("positions --kernel /no/such/file", 3),
    ("angles --lat -10 --lon -20.5", 0), ("--help", 0), ("positions --help", 0), ("--version", 0),
] as [(String, Int32)])
func exitCodes(line: String, code: Int32) {
    let outcome = cli(line)
    #expect(outcome.code == code)
    // Results and errors never share a stream.
    #expect(outcome.out.isEmpty == (code != 0))
    #expect(outcome.err.isEmpty == (code == 0))
}

@Test func clockTimeIsReadAsUT1AfterTheOffset() throws {
    let words = ["--date", "2026-12-25", "--time", "02:15:30.5", "--utc-offset", "+05:30"]
    let moment = try Moment(Arguments(words, valueOptions: ["--date", "--time", "--utc-offset"], flagOptions: []), now: Date())
    #expect(try clockText(moment.ut, milliseconds: true) == "2026-12-24T20:45:30.500")
    #expect(try clockText(moment.ut, offsetSeconds: moment.offset.seconds) == "2026-12-25 02:15:31")
    #expect(try ClockOffset("-08:00").label == "-08:00")
}

@Test func omittedDateUsesTheCurrentTime() throws {
    let report = try object(cli("angles --lat 0 --lon 0 --json"))
    let time = try #require(report["time"] as? [String: Any])
    #expect(time["ut1"] as? String == "2001-09-09T01:46:40.000")
}

// MARK: Formatting

@Test func signsAreCutNotRounded() {
    #expect(signText(29.9999999) == "29°59'59\" Aries")
    #expect(signText(30) == "00°00'00\" Taurus")
    #expect(signText(359.99999999) == "29°59'59\" Pisces")
}

@Test func roundedClockCarriesIntoTheNextYear() throws {
    let ut = try CalendarDate(year: 2026, month: 12, day: 31, hour: 23.9999).toJulianDate()
    #expect(try clockText(ut) == "2027-01-01 00:00:00")
}

@Test func outputStatesTimeAndAyanamsaAssumptions() {
    for line in ["positions --date 2026-12-25 --ayanamsa lahiri --kernel \(kernel.path)",
                 "angles --lat 27.15 --lon 78 --ayanamsa lahiri"] {
        for suffix in ["", " --json"] {
            let outcome = cli(line + suffix)
            #expect(outcome.out.contains("fitted to a reference implementation at J2000, not published"))
            #expect(outcome.out.contains("read as UT1"))
        }
    }
    #expect(cli("positions --help").out.contains("not\npublished"))
}

// MARK: Values against direct library calls

@Test func positionsMatchTheLibrary() throws {
    let report = try object(cli("positions --date 2026-12-25 --time 06:30 --ayanamsa lahiri --json --kernel \(kernel.path)"))
    let rows = try #require(report["positions"] as? [[String: Any]])
    let instant = try Instant(year: 2026, month: 12, day: 25, hour: 6.5)
    let lahiri = try Ayanamsa(.lahiri, anchorMode: .referenceJ2000)
    let expected = try Ephemeris(url: kernel).positions(Body.allCases, at: instant, zodiac: .sidereal(lahiri))
    #expect(rows.count == expected.count)
    for (row, (body, p)) in zip(rows, zip(Body.allCases, expected)) {
        #expect(row["body"] as? String == body.rawValue)
        #expect(try number(row["longitude"]) == p.longitude)
        #expect(try number(row["latitude"]) == p.latitude)
        #expect(try number(row["distance_au"]) == p.distance)
        #expect(try number(row["longitude_speed"]) == p.longitudeSpeed)
        #expect(try number(row["latitude_speed"]) == p.latitudeSpeed)
        #expect(try number(row["distance_speed"]) == p.distanceSpeed)
    }
    let zodiac = try #require(report["zodiac"] as? [String: Any])
    #expect(try number(zodiac["ayanamsa_degrees"]) == lahiri.degrees(at: instant))
}

@Test(arguments: AyanamsaName.allCases)
func anglesMatchTheLibrary(name: AyanamsaName) throws {
    let report = try object(cli("angles --lat 27.15 --lon -78 --date 2026-12-25 --json --ayanamsa \(name.rawValue)"))
    let zodiac: Zodiac = name == .tropical ? .tropical : .sidereal(try Ayanamsa(name, anchorMode: .referenceJ2000))
    let expected = try Instant(year: 2026, month: 12, day: 25).angles(latitude: 27.15, longitude: -78, zodiac: zodiac)
    #expect(try number(report["ascendant"]) == expected.ascendant)
    #expect(try number(report["mc"]) == expected.mc)
    #expect(try number(report["armc"]) == expected.armc)
    #expect(try #require(report["whole_sign_cusps"] as? [Double]) == expected.wholeSignCusps)
}

@Test(arguments: ["rise", "set"], ["sun", "moon"])
func riseAndSetMatchTheLibrary(event: String, name: String) throws {
    let report = try object(cli("\(event) \(name) --lat 27.15 --lon 78 --date 2026-12-25 --utc-offset +05:30 --json --kernel \(kernel.path)"))
    let start = try Instant(year: 2026, month: 12, day: 24, hour: 18.5)
    let observer = try Observer(latitude: 27.15, longitude: 78)
    let body = try #require(Body(rawValue: name)), ephemeris = try Ephemeris(url: kernel)
    let expected = event == "rise" ? try ephemeris.nextRise(body, after: start, at: observer)
                                   : try ephemeris.nextSet(body, after: start, at: observer)
    guard case .event(let time) = expected else { Issue.record("expected an event"); return }
    #expect(report["status"] as? String == "event")
    let found = try #require(report["time"] as? [String: Any])
    #expect(try number(found["jd_ut1"]) == time.ut.value)
    #expect((found["local"] as? String)?.hasPrefix("2026-12-25T") == true)
}

@Test func polarNightIsAResultNotAnError() throws {
    let line = "rise sun --lat 80 --lon 0 --date 2026-12-25 --kernel \(kernel.path)"
    #expect(cli(line).out.contains("stays below the horizon"))
    let report = try object(cli(line + " --json"))
    #expect(report["status"] as? String == "always_below")
    #expect(report["time"] == nil)
}

@Test func eclipsesMatchTheLibrary() throws {
    let report = try object(cli("eclipses 2027 --json --kernel \(kernel.path)"))
    let rows = try #require(report["eclipses"] as? [[String: Any]])
    let expected = try Ephemeris(url: kernel).eclipses(from: Instant(year: 2027, month: 1, day: 1),
                                                       through: Instant(year: 2028, month: 1, day: 1))
    #expect(!expected.isEmpty && rows.count == expected.count)
    for (row, eclipse) in zip(rows, expected) {
        #expect(row["body"] as? String == eclipse.body.rawValue)
        #expect(row["kind"] as? String == eclipse.kind.rawValue)
        #expect(try number((row["greatest"] as? [String: Any])?["jd_tt"]) == eclipse.time.tt.value)
    }
}

// MARK: Planetary data

@Test func missingDataExplainsHowToGetItAndDownloadsNothing() {
    let store = emptyStore()
    let outcome = cli(["positions"], store: store)
    #expect(outcome.err.contains("nirayana fetch-data") && outcome.err.contains("--kernel"))
    #expect(!FileManager.default.fileExists(atPath: store.folder.path))
}

@Test func datesOutsideTheFileHaveTheirOwnExitCode() throws {
    let outcome = cli("positions --date 1950-01-01 --kernel \(kernel.path)")
    #expect(outcome.code == 4 && outcome.err.contains("coverage"))

    // The subset stands in for DE440s here; the message must point to the full file.
    let store = try filledStore()
    defer { discard(store) }
    try FileManager.default.removeItem(at: store.path(store.full))
    #expect(cli(["positions", "--date", "2026-12-25"], store: store).code == 0)
    let outside = cli(["positions", "--date", "1950-01-01"], store: store)
    #expect(outside.code == 4 && outside.err.contains("fetch-data --full"))
}

@Test func pinsMatchTheRepositoryDownloader() throws {
    let script = try String(contentsOf: repository.appendingPathComponent("tools/fetch_de440.py"), encoding: .utf8)
    for pin in [KernelPin.small, .full] { #expect(script.contains("\"\(pin.name)\": (\(pin.size), \"\(pin.sha256)\")")) }
    #expect(script.contains("\"\(KernelStore.jpl.absoluteString)\""))
    #expect(KernelStore(environment: ["HOME": "/home/me"]).folder.path == "/home/me/.cache/nirayana")
    #expect(KernelStore(environment: ["HOME": "/home/me", "XDG_CACHE_HOME": "/x"]).folder.path == "/x/nirayana")
    for ignored in ["", "cache", "./cache", "../x", "~/cache"] {
        #expect(KernelStore(environment: ["HOME": "/home/me", "XDG_CACHE_HOME": ignored]).folder.path == "/home/me/.cache/nirayana")
    }
}

@Test func damagedCachedFilesAreNeverUsed() throws {
    let store = try filledStore()
    defer { discard(store) }
    let commands = [["positions", "--date", "2026-12-25"], ["rise", "sun", "--lat", "1", "--lon", "1", "--date", "2026-12-25"],
                    ["eclipses", "2027"], ["fetch-data"]]
    for command in commands { #expect(cli(command, store: store).code == 0) }

    // Flip one low bit of a coefficient: the file keeps its size and still opens as a valid kernel.
    func damage(_ pin: KernelPin) throws {
        var bytes = try Data(contentsOf: kernel)
        bytes[bytes.count / 2 / 8 * 8] ^= 1
        try bytes.write(to: store.path(pin))
        _ = try Ephemeris(url: store.path(pin))
    }
    func refused(_ command: [String], _ pin: KernelPin) {
        let outcome = cli(command, store: store)
        #expect(outcome.code == 1 && outcome.out.isEmpty)
        #expect(outcome.err.contains(store.path(pin).path) && outcome.err.contains("SHA-256"))
    }
    // A good full file does not hide a bad small one.
    try damage(store.small)
    for command in commands { refused(command, store.small) }

    // The full file is read alone, or for dates the small one lacks.
    try damage(store.full)
    try FileManager.default.removeItem(at: store.path(store.small))
    refused(commands[0], store.full)
    try FileManager.default.copyItem(at: kernel, to: store.path(store.small))
    #expect(cli(commands[0], store: store).code == 0)
    refused(["positions", "--date", "1950-01-01"], store.full)

    try Data("short".utf8).write(to: store.path(store.small))
    #expect(cli(commands[0], store: store).err.contains("5 bytes"))
}

@Test func cachedFilesMayBeLinks() throws {
    let store = try filledStore()
    defer { discard(store) }
    try FileManager.default.removeItem(at: store.path(store.small))
    try FileManager.default.createSymbolicLink(at: store.path(store.small), withDestinationURL: store.path(store.full))
    #expect(cli(["positions", "--date", "2026-12-25"], store: store).code == 0)
    #expect(cli(["fetch-data"], store: store).code == 0)
}

@Test func cachedFilesAreVerifiedAndNeverOverwritten() throws {
    let store = emptyStore()
    defer { discard(store) }
    try FileManager.default.createDirectory(at: store.folder, withIntermediateDirectories: true)
    try Data("bad".utf8).write(to: store.path(.small))
    let outcome = cli(["fetch-data"], store: store)
    #expect(outcome.code == 1 && outcome.err.contains("remove it"))
    #expect(try Data(contentsOf: store.path(.small)) == Data("bad".utf8))
}

@Test func systemErrorsReadAsPlainSentences() throws {
    let blocked = FileManager.default.temporaryDirectory.appendingPathComponent("nirayana-cli-\(UUID().uuidString)")
    defer { try? FileManager.default.removeItem(at: blocked) }
    try Data().write(to: blocked)
    let outcome = cli(["fetch-data"], store: KernelStore(environment: ["XDG_CACHE_HOME": blocked.path]))
    #expect(outcome.code == 1 && !outcome.err.contains("Error Domain"))
}

/// Serves a folder on this machine only. Foundation on Linux cannot download file: URLs.
private func withServer(_ folder: URL, _ body: (URL) throws -> Void) throws {
    let server = Process(), out = Pipe()
    server.executableURL = URL(fileURLWithPath: "/usr/bin/env")
    server.arguments = ["python3", "-u", "-m", "http.server", "0", "--bind", "127.0.0.1", "--directory", folder.path]
    server.standardOutput = out
    server.standardError = FileHandle.nullDevice
    try server.run()
    // On Linux a child of a test inherits a blocked SIGTERM, so terminate() would never end it.
    defer { kill(server.processIdentifier, SIGKILL); server.waitUntilExit() }
    // Its first line ends with the address: "... port 49152 (http://127.0.0.1:49152/) ..."
    var line = ""
    while !line.contains("/)"), case let data = out.fileHandleForReading.availableData, !data.isEmpty {
        line += String(decoding: data, as: UTF8.self)
    }
    let address = line.split(whereSeparator: { "()".contains($0) }).first { $0.hasPrefix("http://127.0.0.1:") }
    let url = try #require(address.flatMap { URL(string: String($0)) })
    try body(url)
}

@Test func downloadsAreVerifiedBeforeTheyAreKept() throws {
    let size = try Data(contentsOf: kernel).count, hash = try KernelStore.sha256(kernel)
    #expect(try KernelStore.systemSHA256(kernel) == hash)
    let good = KernelPin(name: kernel.lastPathComponent, size: size, sha256: hash)
    let bad = [(KernelPin(name: good.name, size: size, sha256: String(repeating: "0", count: 64)), "SHA-256, so it was discarded"),
               (KernelPin(name: good.name, size: size + 1, sha256: hash), "not the expected \(size + 1) bytes"),
               (KernelPin(name: good.name, size: size - 1, sha256: hash), "not the expected \(size - 1) bytes"),
               (KernelPin(name: "absent.bsp", size: size, sha256: hash), "status 404")]
    try withServer(kernel.deletingLastPathComponent()) { address in
        var store = emptyStore()
        defer { discard(store) }
        store.source = address
        for (pin, reason) in bad {
            store.small = pin
            let outcome = cli(["fetch-data"], store: store)
            #expect(outcome.code == 1 && outcome.out.isEmpty && outcome.err.contains(reason), "\(outcome.err)")
            let left = try FileManager.default.contentsOfDirectory(atPath: store.folder.path)
            #expect(left.isEmpty, "\(left)")
        }
        store.small = good
        #expect(cli(["fetch-data"], store: store).out == store.path(good).path)
        let kept = try KernelStore.sha256(store.path(good))
        #expect(kept == hash)
        #expect(cli(["positions", "--date", "2026-12-25"], store: store).code == 0)
    }
}

// MARK: The built program

private final class BundleToken {}

@Test func builtProgramUsesStreamsAndExitCodes() throws {
    #if os(macOS)
    let products = Bundle(for: BundleToken.self).bundleURL.deletingLastPathComponent()
    #else
    let products = Bundle.main.bundleURL
    #endif
    func launch(_ arguments: [String]) throws -> Outcome {
        let process = Process(), out = Pipe(), err = Pipe()
        process.executableURL = products.appendingPathComponent("nirayana")
        process.arguments = arguments
        process.standardOutput = out; process.standardError = err
        try process.run()
        let output = out.fileHandleForReading.readDataToEndOfFile(), errors = err.fileHandleForReading.readDataToEndOfFile()
        process.waitUntilExit()
        return Outcome(code: process.terminationStatus, out: String(decoding: output, as: UTF8.self),
                       err: String(decoding: errors, as: UTF8.self))
    }
    #expect(try launch(["--version"]).out == "nirayana \(cliVersion)\n")
    let bad = try launch(["nonsense"])
    #expect(bad.code == 2 && bad.out.isEmpty && bad.err.hasPrefix("nirayana: "))
}
