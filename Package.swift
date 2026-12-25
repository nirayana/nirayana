// swift-tools-version: 6.0
// SPDX-License-Identifier: MIT
import PackageDescription

let package = Package(
    name: "Nirayana",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [
        .library(name: "Nirayana", targets: ["Nirayana"]),
        .executable(name: "NirayanaProbe", targets: ["NirayanaProbe"]),
        .executable(name: "nirayana", targets: ["NirayanaCLI"]),
    ],
    targets: [
        .target(name: "CERFA", exclude: ["LICENSE"], publicHeadersPath: "include"),
        .target(name: "Nirayana", dependencies: ["CERFA"]),
        .testTarget(name: "NirayanaTests", dependencies: ["Nirayana"]),
        // Named apart from the library: "nirayana" and "Nirayana" are one path on most Macs.
        .executableTarget(name: "NirayanaCLI", dependencies: ["Nirayana"]),
        .testTarget(name: "NirayanaCLITests", dependencies: ["NirayanaCLI"]),
        .executableTarget(name: "NirayanaProbe", dependencies: ["Nirayana"],
                          path: "bench", exclude: ["run.py", "m2.py", "m3.py", "m4.py", "m5.py", "release.py", "adoption.py", "adoption_parity.py", "latitude.py", "typescript_parity.py"], sources: ["Probe.swift", "AngleProbe.swift", "EventProbe.swift", "EclipseProbe.swift", "ReleaseProbe.swift", "AdoptionProbe.swift", "LatitudeProbe.swift"]),
    ],
    swiftLanguageModes: [.v6]
)
