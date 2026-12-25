// SPDX-License-Identifier: MIT
import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
#if canImport(CryptoKit)
import CryptoKit
#endif

/// JPL files, sizes and hashes; must match tools/fetch_de440.py.
struct KernelPin: Equatable, Sendable {
    let name: String
    let size: Int
    let sha256: String
    static let small = KernelPin(name: "de440s.bsp", size: 32_726_016,
        sha256: "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2")
    static let full = KernelPin(name: "de440.bsp", size: 119_799_808,
        sha256: "a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5")
}

struct KernelStore: Sendable {
    static let jpl = URL(string: "https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/")!
    let folder: URL
    var source = KernelStore.jpl
    var small = KernelPin.small, full = KernelPin.full

    /// The cache used by tools/fetch_de440.py: $XDG_CACHE_HOME/nirayana, else ~/.cache/nirayana.
    /// A relative XDG_CACHE_HOME is ignored, as its specification requires; it would depend on the current folder.
    init(environment: [String: String]) {
        let base: URL
        if let xdg = environment["XDG_CACHE_HOME"], xdg.hasPrefix("/") { base = URL(fileURLWithPath: xdg) }
        else {
            let home = environment["HOME"].map { URL(fileURLWithPath: $0) } ?? FileManager.default.homeDirectoryForCurrentUser
            base = home.appendingPathComponent(".cache")
        }
        folder = base.appendingPathComponent("nirayana")
    }

    func path(_ pin: KernelPin) -> URL { folder.appendingPathComponent(pin.name) }
    func has(_ pin: KernelPin) -> Bool { FileManager.default.fileExists(atPath: path(pin).path) }

    /// The path of a cached file, or nil if absent. Checked on every use: a damaged coefficient still reads as a number.
    func verified(_ pin: KernelPin) throws -> URL? {
        guard has(pin) else { return nil }
        try KernelStore.verify(path(pin), pin)
        return path(pin)
    }

    /// Return a verified cached file, downloading it first if absent. A bad cached file is never overwritten.
    func fetch(_ pin: KernelPin, report: @escaping @Sendable (String) -> Void) throws -> URL {
        let destination = path(pin)
        if let file = try verified(pin) {
            report("Already downloaded and verified.")
            return file
        }
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let partial = folder.appendingPathComponent(".\(pin.name).\(UUID().uuidString).part")
        defer { try? FileManager.default.removeItem(at: partial) }
        let address = source.appendingPathComponent(pin.name)
        report("Downloading \(pin.name) (\((pin.size + 500_000) / 1_000_000) MB) from \(address.absoluteString)")
        try Download(pin: pin, destination: partial, report: report).run(address)
        if let problem = try KernelStore.problem(partial, pin) {
            throw CLIError(code: 1, message: "the downloaded file \(problem), so it was discarded; try again")
        }
        try FileManager.default.moveItem(at: partial, to: destination)
        report("Size and SHA-256 verified.")
        return destination
    }

    static func verify(_ file: URL, _ pin: KernelPin) throws {
        if let problem = try problem(file, pin) {
            throw CLIError(code: 1, message: "\(file.path) \(problem); remove it and try again")
        }
    }

    /// How a file differs from its pin, or nil if it matches.
    private static func problem(_ file: URL, _ pin: KernelPin) throws -> String? {
        // The attributes of a link describe the link, not the file it names.
        let target = file.resolvingSymlinksInPath().path
        let size = try FileManager.default.attributesOfItem(atPath: target)[.size] as? Int ?? -1
        guard size == pin.size else { return "has \(size) bytes, expected \(pin.size)" }
        return try sha256(file) == pin.sha256 ? nil : "does not match its recorded SHA-256"
    }

    static func sha256(_ file: URL) throws -> String {
        #if canImport(CryptoKit)
        let handle = try FileHandle(forReadingFrom: file)
        defer { try? handle.close() }
        var hash = SHA256()
        while let chunk = try handle.read(upToCount: 1 << 20), !chunk.isEmpty { hash.update(data: chunk) }
        return hash.finalize().map { String(format: "%02x", $0) }.joined()
        #else
        return try systemSHA256(file)
        #endif
    }

    #if os(macOS) || os(Linux)
    /// Used where CryptoKit does not exist, to avoid a package dependency.
    static func systemSHA256(_ file: URL) throws -> String {
        let process = Process(), pipe = Pipe()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        process.arguments = ["sha256sum", file.path]
        process.standardOutput = pipe
        try process.run()
        let output = String(decoding: try read(pipe), as: UTF8.self)
        process.waitUntilExit()
        // sha256sum starts the line with a backslash when it has to escape the file name.
        let digest = output.drop { $0 == "\\" }.prefix(64)
        guard process.terminationStatus == 0, digest.count == 64 else {
            throw CLIError(code: 1, message: "could not run sha256sum to verify \(file.path)")
        }
        return String(digest)
    }

    /// Reads to the end, or until `done`. A signal can interrupt a read; Foundation on Linux then stops the program.
    static func read(_ pipe: Pipe, until done: (Data) -> Bool = { _ in false }) throws -> Data {
        var data = Data(), buffer = [UInt8](repeating: 0, count: 4096)
        while !done(data) {
            let count = Foundation.read(pipe.fileHandleForReading.fileDescriptor, &buffer, buffer.count)
            if count > 0 { data.append(contentsOf: buffer[..<count]) }
            else if count == 0 { break }
            else if errno != EINTR { throw CocoaError(.fileReadUnknown) }
        }
        return data
    }
    #endif
}

/// Blocking download to a file. State is touched only by the session's serial delegate queue
/// until `finished` is signalled, then only by the waiting thread.
private final class Download: NSObject, URLSessionDownloadDelegate, @unchecked Sendable {
    private let pin: KernelPin
    private let destination: URL
    private let report: @Sendable (String) -> Void
    private let finished = DispatchSemaphore(value: 0)
    private var failure: String?
    private var wrongSize = false
    private var reported = 0

    init(pin: KernelPin, destination: URL, report: @escaping @Sendable (String) -> Void) {
        self.pin = pin; self.destination = destination; self.report = report
    }

    func run(_ address: URL) throws {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.timeoutIntervalForRequest = 120
        let session = URLSession(configuration: configuration, delegate: self, delegateQueue: nil)
        defer { session.invalidateAndCancel() }
        session.downloadTask(with: address).resume()
        finished.wait()
        if let failure { throw CLIError(code: 1, message: "download failed: \(failure)") }
    }

    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask, didWriteData bytesWritten: Int64,
                    totalBytesWritten: Int64, totalBytesExpectedToWrite: Int64) {
        if totalBytesWritten > pin.size || (totalBytesExpectedToWrite > 0 && totalBytesExpectedToWrite != pin.size) {
            wrongSize = true
            downloadTask.cancel()
            return
        }
        let quarter = Int(totalBytesWritten) * 4 / pin.size
        if quarter > reported { reported = quarter; report("\(quarter * 25)%") }
    }

    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask, didFinishDownloadingTo location: URL) {
        guard !wrongSize, serverProblem(downloadTask.response) == nil else { return }
        do { try FileManager.default.moveItem(at: location, to: destination) }
        catch { failure = error.localizedDescription }
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: (any Error)?) {
        // Linux sets the response only by now. A refusal also explains a wrong size, so it is reported first.
        failure = serverProblem(task.response) ?? failure
            ?? (wrongSize ? "the server's file is not the expected \(pin.size) bytes" : error?.localizedDescription)
        finished.signal()
    }

    private func serverProblem(_ response: URLResponse?) -> String? {
        guard let status = (response as? HTTPURLResponse)?.statusCode, status != 200 else { return nil }
        return "the server replied with status \(status)"
    }
}
