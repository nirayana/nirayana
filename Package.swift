// swift-tools-version: 6.0
// SPDX-License-Identifier: MIT
import PackageDescription

let package = Package(
    name: "Nirayana",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [
        .library(name: "Nirayana", targets: ["Nirayana"]),
        .executable(name: "NirayanaProbe", targets: ["NirayanaProbe"]),
    ],
    targets: [
        .target(name: "CERFA", exclude: ["LICENSE"], publicHeadersPath: "include"),
        .target(name: "Nirayana", dependencies: ["CERFA"]),
        .testTarget(name: "NirayanaTests", dependencies: ["Nirayana"]),
        .executableTarget(name: "NirayanaProbe", dependencies: ["Nirayana"],
                          path: "bench", exclude: ["run.py", "m2.py", "m3.py", "m4.py", "m5.py", "release.py", "adoption.py", "adoption_parity.py", "latitude.py"], sources: ["Probe.swift", "AngleProbe.swift", "EventProbe.swift", "EclipseProbe.swift", "ReleaseProbe.swift", "AdoptionProbe.swift", "LatitudeProbe.swift"]),
    ],
    swiftLanguageModes: [.v6]
)
