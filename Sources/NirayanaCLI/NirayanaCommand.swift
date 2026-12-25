// SPDX-License-Identifier: MIT
import Foundation
import Nirayana

/// Must equal the release tag; the Homebrew formula tests it.
let cliVersion = "1.2.0"

/// Everything a command reads from or writes to its surroundings, so tests can replace it.
struct Context {
    var store: KernelStore
    var now: Date
    var out: (String) -> Void
    var err: @Sendable (String) -> Void
}

private struct Command: Sendable {
    let help: String
    let values: Set<String>
    let flags: Set<String>
    let run: @Sendable (Arguments, Context) throws -> String
}

private let whenHelp = """
      --date YYYY-MM-DD    Gregorian date; without it, the current time is used
      --time HH:MM[:SS]    clock time, default 00:00
      --utc-offset +HH:MM  offset of that clock, default +00:00
    """
private let ayanamsaHelp = """
      --ayanamsa NAME      tropical (default), lahiri, krishnamurti, raman,
                           yukteshwar or fagan_bradley
    """
private let placeHelp = """
      --lat DEGREES        latitude, north positive
      --lon DEGREES        longitude, east positive
    """
private let jsonHelp = "  --json               print JSON; angles are degrees"
private let kernelHelp = "  --kernel PATH        JPL file to use instead of the downloaded one"
private let timeHelp = """
    The library works in UT1. The clock time minus its offset is read as UT1.
    UTC differs from UT1 by less than 0.9 s, and no correction is applied.
    """
private let provenanceHelp = """
    The named ayanamsas are fitted to a reference implementation at J2000, not
    published definitions.
    """
private let whenOptions: Set<String> = ["--date", "--time", "--utc-offset"]

private func eventCommand(_ event: String) -> Command {
    Command(help: """
        Usage: nirayana \(event) sun|moon --lat DEGREES --lon DEGREES [options]

        Finds the next \(event) in the 24 hours after the given time.

        \(placeHelp)
        \(whenHelp)
        \(kernelHelp)
        \(jsonHelp)

        No \(event) in that window is a valid result: exit code 0, with the reason shown.

        \(timeHelp)
        """, values: whenOptions.union(["--lat", "--lon", "--kernel"]), flags: ["--json"],
            run: { try riseOrSet(event, $0, $1) })
}

private let commands: [String: Command] = [
    "positions": Command(help: """
        Usage: nirayana positions [options]

        Geocentric apparent positions of the Sun, Moon, planets, Pluto and lunar nodes.

        \(whenHelp)
        \(ayanamsaHelp)
        \(kernelHelp)
        \(jsonHelp)

        \(provenanceHelp)

        \(timeHelp)
        """, values: whenOptions.union(["--ayanamsa", "--kernel"]), flags: ["--json"], run: positions),
    "angles": Command(help: """
        Usage: nirayana angles --lat DEGREES --lon DEGREES [options]

        Ascendant, midheaven, ARMC and whole-sign houses. Needs no planetary data.

        \(placeHelp)
        \(whenHelp)
        \(ayanamsaHelp)
        \(jsonHelp)

        \(provenanceHelp)

        \(timeHelp)
        """, values: whenOptions.union(["--lat", "--lon", "--ayanamsa"]), flags: ["--json"], run: angles),
    "rise": eventCommand("rise"),
    "set": eventCommand("set"),
    "eclipses": Command(help: """
        Usage: nirayana eclipses YEAR [options]

        Solar and lunar eclipses anywhere on Earth in a year.

          --utc-offset +HH:MM  show times at this offset, default +00:00
        \(kernelHelp)
        \(jsonHelp)

        \(timeHelp)
        """, values: ["--utc-offset", "--kernel"], flags: ["--json"], run: eclipses),
    "fetch-data": Command(help: """
        Usage: nirayana fetch-data [--full] [--json]

        Downloads JPL planetary data, checks its size and SHA-256, and prints its path.
        Files go in $XDG_CACHE_HOME/nirayana, or ~/.cache/nirayana. Other commands
        repeat the check each time they read one.

        Default: DE440s, 33 MB, years 1850 to 2149.
          --full               DE440, 120 MB, years 1550 to 2649
          --json               print JSON
        """, values: [], flags: ["--full", "--json"], run: fetchData),
]

private let mainHelp = """
    Usage: nirayana COMMAND [options]

    Planetary positions from JPL DE440.

      positions    positions of the Sun, Moon, planets and nodes
      angles       ascendant, midheaven and houses (needs no data file)
      rise, set    next rise or set of the Sun or Moon
      eclipses     solar and lunar eclipses in a year
      fetch-data   download the planetary data file

      --help       help for nirayana, or for a command
      --version    print the version

    Examples:
      nirayana fetch-data
      nirayana positions --date 2026-12-25 --ayanamsa lahiri
      nirayana angles --lat 27.15 --lon 78
      nirayana rise sun --lat 27.15 --lon 78 --date 2026-12-25 --utc-offset +05:30
      nirayana eclipses 2027

    Exit codes: 0 success, 1 failure, 2 bad arguments, 3 planetary data missing,
    4 date outside the data file. Errors go to standard error.
    """

func run(_ words: [String], _ context: Context) -> Int32 {
    func fail(_ error: CLIError) -> Int32 {
        context.err("nirayana: \(error.message)")
        return error.code
    }
    guard let name = words.first else { context.err(mainHelp); return 2 }
    if ["--help", "-h", "help"].contains(name) { context.out(mainHelp); return 0 }
    if name == "--version" { context.out("nirayana \(cliVersion)"); return 0 }
    guard let command = commands[name] else { return fail(.usage("unknown command '\(name)'; see nirayana --help")) }
    let rest = Array(words.dropFirst())
    if rest.contains("--help") || rest.contains("-h") { context.out(command.help); return 0 }
    do {
        let arguments = try Arguments(rest, valueOptions: command.values, flagOptions: command.flags)
        context.out(try command.run(arguments, context))
        return 0
    } catch let error as CLIError {
        return fail(error.code == 2 ? .usage(error.message + "; see nirayana \(name) --help") : error)
    } catch let error as SPKError where error.isCoverage {
        return fail(.outsideCoverage(error.description))
    } catch EventError.invalidInput(let message) {
        return fail(.usage(message))
    } catch AngleError.invalidInput(let message) {
        return fail(.usage(message))
    } catch let error as CocoaError {
        return fail(CLIError(code: 1, message: error.localizedDescription))
    } catch let error as any CustomStringConvertible & Error {
        return fail(CLIError(code: 1, message: error.description))
    } catch {
        return fail(CLIError(code: 1, message: error.localizedDescription))
    }
}

@main struct NirayanaCommand {
    static func main() {
        let context = Context(store: KernelStore(environment: ProcessInfo.processInfo.environment), now: Date(),
                              out: { print($0) },
                              err: { FileHandle.standardError.write(Data(($0 + "\n").utf8)) })
        exit(run(Array(CommandLine.arguments.dropFirst()), context))
    }
}
