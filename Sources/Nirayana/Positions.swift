// SPDX-License-Identifier: MIT
import Foundation
import CERFA

public enum Body: String, Sendable, Codable, CaseIterable {
    case sun, moon, mercury, venus, mars, jupiter, saturn, uranus, neptune, pluto
    case meanNode = "mean_node"
    case trueNode = "true_node"
}
public enum PositionOrigin: String, Sendable, Codable { case geocentric, heliocentric }
public enum PositionFrame: String, Sendable, Codable { case ecliptic, equatorial }
public enum PositionEquinox: String, Sendable, Codable {
    case trueOfDate = "true_of_date"
    case meanOfDate = "mean_of_date"
}
public enum PlanetReference: String, Sendable, Codable { case center, barycenter }

public struct PositionOptions: Sendable {
    public let origin: PositionOrigin
    public let frame: PositionFrame
    public let equinox: PositionEquinox
    public let lightTime: Bool
    public let solarDeflection: Bool
    public let aberration: Bool
    public let precessionNutation: Bool
    public let planetReference: PlanetReference
    public let lightTimeToleranceSeconds: Double
    public let lightTimeMaxIterations: Int
    public let deflectionLimiter: Double
    public let speedStepSeconds: Double

    public init(origin: PositionOrigin = .geocentric, frame: PositionFrame = .ecliptic,
                equinox: PositionEquinox = .trueOfDate, lightTime: Bool = true,
                solarDeflection: Bool = true, aberration: Bool = true,
                precessionNutation: Bool = true, planetReference: PlanetReference = .barycenter,
                lightTimeToleranceSeconds: Double = 1e-7, lightTimeMaxIterations: Int = 12,
                deflectionLimiter: Double = 1e-6, speedStepSeconds: Double = 60.0) {
        self.origin = origin; self.frame = frame; self.equinox = equinox
        self.lightTime = lightTime; self.solarDeflection = solarDeflection
        self.aberration = aberration; self.precessionNutation = precessionNutation
        self.planetReference = planetReference
        self.lightTimeToleranceSeconds = lightTimeToleranceSeconds
        self.lightTimeMaxIterations = lightTimeMaxIterations
        self.deflectionLimiter = deflectionLimiter; self.speedStepSeconds = speedStepSeconds
    }

    internal func validate() throws {
        guard lightTimeToleranceSeconds.isFinite, lightTimeToleranceSeconds > 0,
              deflectionLimiter.isFinite, deflectionLimiter > 0,
              speedStepSeconds.isFinite, speedStepSeconds >= 0.001, speedStepSeconds <= 3600,
              lightTimeMaxIterations > 0 else {
            throw PositionError.invalidConvention("positive finite convergence/limiter/step required; 0.001 <= step <= 3600 s and iterations >= 1")
        }
    }
}

public struct Position: Sendable, Codable, Equatable {
    public let longitude: Double
    public let latitude: Double
    public let distance: Double
    public let longitudeSpeed: Double
    public let latitudeSpeed: Double
    public let distanceSpeed: Double
}

internal let astronomicalUnit = 149597870.7
private let lightSpeed = 299792.458
private let degreesPerRadian = 180.0 / Double.pi
internal typealias Matrix = [[Double]]

private func dot(_ a: [Double], _ b: [Double]) -> Double {
    (a[0]*b[0] + a[1]*b[1]) + a[2]*b[2]
}
private func norm(_ a: [Double]) -> Double { sqrt(dot(a, a)) }
private func unit(_ a: [Double]) throws -> [Double] {
    let length = norm(a)
    guard length.isFinite, length > 0 else { throw PositionError.undefinedDirection }
    return a.map { $0 / length }
}
private func subtract(_ a: [Double], _ b: [Double]) -> [Double] {
    (0..<3).map { a[$0] - b[$0] }
}
internal func multiply(_ matrix: Matrix, _ vector: [Double]) -> [Double] {
    matrix.map { dot($0, vector) }
}
internal func transpose(_ matrix: Matrix) -> Matrix {
    (0..<3).map { i in (0..<3).map { j in matrix[j][i] } }
}
internal func orientation(_ instant: Instant, trueEquinox: Bool, ecliptic: Bool,
                         enabled: Bool = true) -> Matrix {
    var matrix: Matrix
    var epsilon = 0.0
    if enabled {
        let (first, second) = instant.tt.parts
        var flat = [Double](repeating: 0, count: 9)
        nirayana_orientation(first, second, trueEquinox ? 1 : 0, &flat, &epsilon)
        matrix = (0..<3).map { Array(flat[3*$0..<3*$0+3]) }
    } else {
        matrix = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        epsilon = eraObl06(2451545.0, 0.0)
    }
    if ecliptic {
        let cosine = cos(epsilon), sine = sin(epsilon)
        let y = (0..<3).map { cosine*matrix[1][$0] + sine*matrix[2][$0] }
        let z = (0..<3).map { -sine*matrix[1][$0] + cosine*matrix[2][$0] }
        matrix = [matrix[0], y, z]
    }
    return matrix
}
private func targetID(_ body: Body, _ reference: PlanetReference) -> Int {
    let identifier: Int
    switch body {
    case .sun: return 10
    case .moon: return 301
    case .mercury: identifier = 1
    case .venus: identifier = 2
    case .mars: identifier = 4
    case .jupiter: identifier = 5
    case .saturn: identifier = 6
    case .uranus: identifier = 7
    case .neptune: identifier = 8
    case .pluto: identifier = 9
    case .meanNode, .trueNode: return 0
    }
    return reference == .barycenter ? identifier : identifier * 100 + 99
}

internal struct SampleContext: Sendable {
    let instant: Instant
    let time: Double
    let matrix: Matrix
    let mean: Matrix?
    let observer: StateVector?
    let sun: StateVector?
    let solar: [Double]
    let solarDistance: Double
    let velocity: [Double]
    let factor: Double
    let offset: Double
}

extension Ephemeris {
    internal func sampleContext(_ bodies: [Body], _ instant: Instant, _ options: PositionOptions,
                               _ zodiac: Zodiac, observerOffset: StateVector? = nil, outputMatrix: Matrix? = nil) throws -> SampleContext {
        try coverage.require(instant)
        let date = instant.tdb
        let time = ((Double(date.dayNumber) - 2451545.0) - 0.5) * 86400.0 + date.hour * 3600.0
        let matrix = outputMatrix ?? orientation(instant, trueEquinox: options.equinox == .trueOfDate && !zodiac.usesMeanEquinox,
                                 ecliptic: options.frame == .ecliptic, enabled: options.precessionNutation)
        let mean = bodies.contains { $0 == .meanNode || $0 == .trueNode }
            ? orientation(instant, trueEquinox: false, ecliptic: true) : nil
        let center = options.origin == .geocentric ? 399 : 10
        let material = bodies.contains {
            $0 != .meanNode && $0 != .trueNode && targetID($0, options.planetReference) != center
        }
        var observer = material ? try kernel.state(target: center, center: 0, tdbSeconds: time) : nil
        if let base = observer, let observerOffset { observer = base + observerOffset }
        var sun: StateVector?
        var solar: [Double] = [], velocity: [Double] = []
        var solarDistance = 0.0, factor = 1.0
        if let observer, options.solarDeflection || options.aberration {
            let solarState = center == 10 ? observer : try kernel.state(target: 10, center: 0, tdbSeconds: time)
            sun = solarState
            solar = subtract(observer.position, solarState.position)
            solarDistance = norm(solar) / astronomicalUnit
            if options.aberration {
                velocity = observer.velocity.map { $0 / lightSpeed }
                factor = sqrt(1.0 - dot(velocity, velocity))
            }
        }
        return SampleContext(instant: instant, time: time, matrix: matrix, mean: mean,
            observer: observer, sun: sun, solar: solar, solarDistance: solarDistance,
            velocity: velocity, factor: factor, offset: zodiac.degrees(at: instant))
    }

    internal func direction(_ body: Body, _ context: SampleContext,
                           _ options: PositionOptions) throws -> [Double] {
        let instant = context.instant, time = context.time, matrix = context.matrix
        var vector: [Double]
        let distance: Double
        if body == .meanNode || body == .trueNode {
            guard options.origin == .geocentric else {
                throw PositionError.invalidConvention("lunar nodes require geocentric origin")
            }
            guard let mean = context.mean else { throw PositionError.undefinedDirection }
            let node: [Double]
            if body == .meanNode {
                let (first, second) = instant.tt.parts
                let angle = eraFaom03(((first - 2451545.0) + second) / 36525.0)
                node = [cos(angle), sin(angle), 0.0]
            } else {
                let state = try kernel.state(target: 301, center: 399, tdbSeconds: time)
                let r = multiply(mean, state.position), v = multiply(mean, state.velocity)
                let hx = r[1]*v[2] - r[2]*v[1]
                let hy = r[2]*v[0] - r[0]*v[2]
                node = try unit([-hy, hx, 0.0])
            }
            vector = multiply(matrix, multiply(transpose(mean), node))
            distance = 0.0
        } else {
            let target = targetID(body, options.planetReference)
            let center = options.origin == .geocentric ? 399 : 10
            if target == center { return [wrapDegrees(-context.offset), 0.0, 0.0] }
            guard let observer = context.observer else { throw PositionError.undefinedDirection }
            var delay = 0.0
            if options.lightTime {
                var converged = false
                for _ in 0..<options.lightTimeMaxIterations {
                    let state = try kernel.state(target: target, center: 0, tdbSeconds: time - delay)
                    let next = norm(subtract(state.position, observer.position)) / lightSpeed
                    converged = abs(next - delay) <= options.lightTimeToleranceSeconds
                    delay = next
                    if converged { break }
                }
                guard converged else { throw PositionError.convergence }
            }
            let state = try kernel.state(target: target, center: 0, tdbSeconds: time - delay)
            let relative = subtract(state.position, observer.position)
            distance = norm(relative) / astronomicalUnit
            vector = try unit(relative)
            if options.solarDeflection || options.aberration {
                guard let sun = context.sun else { throw PositionError.undefinedDirection }
                let solar = context.solar, solarDistance = context.solarDistance
                if options.solarDeflection && body != .sun && center != 10 {
                    var source = try unit(subtract(state.position, sun.position))
                    var observerDirection = try unit(solar)
                    var result = [Double](repeating: 0, count: 3)
                    eraLd(1.0, &vector, &source, &observerDirection, solarDistance,
                          options.deflectionLimiter / (solarDistance * solarDistance), &result)
                    vector = try unit(result)
                }
                if options.aberration {
                    var velocity = context.velocity
                    let factor = context.factor
                    var result = [Double](repeating: 0, count: 3)
                    eraAb(&vector, &velocity, center != 10 ? solarDistance : Double.infinity, factor, &result)
                    vector = result
                }
            }
            vector = multiply(matrix, vector)
        }
        var longitude = wrapDegrees(atan2(vector[1], vector[0]) * degreesPerRadian)
        var latitude = atan2(vector[2], sqrt(vector[0]*vector[0] + vector[1]*vector[1])) * degreesPerRadian
        if (body == .meanNode || body == .trueNode) && options.frame == .ecliptic && options.precessionNutation {
            latitude = 0.0
        }
        longitude = wrapDegrees(longitude - context.offset)
        return [longitude, latitude, distance]
    }

    private func validateBodies(_ bodies: [Body], _ options: PositionOptions) throws {
        if options.origin != .geocentric && bodies.contains(where: { $0 == .meanNode || $0 == .trueNode }) {
            throw PositionError.invalidConvention("lunar nodes require geocentric origin")
        }
    }

    private func preparedPositions(_ bodies: [Body], _ instant: Instant, _ zodiac: Zodiac,
                                   _ options: PositionOptions) throws -> [Position] {
        try coverage.require(instant)
        if bodies.isEmpty { return [] }
        let step = options.speedStepSeconds
        let model = try ConstantDeltaT(instant.deltaTSeconds)
        let before = try Instant(ut: instant.ut.addingSeconds(-step), deltaT: model)
        let after = try Instant(ut: instant.ut.addingSeconds(step), deltaT: model)
        let at = try sampleContext(bodies, instant, options, zodiac)
        let minus = try sampleContext(bodies, before, options, zodiac)
        let plus = try sampleContext(bodies, after, options, zodiac)
        let span = 2.0 * step / 86400.0
        return try bodies.map { body in
            let value = try direction(body, at, options)
            let left = try direction(body, minus, options)
            let right = try direction(body, plus, options)
            let speed = (wrapDegrees(right[0] - left[0] + 180.0) - 180.0) / span
            return Position(longitude: value[0], latitude: value[1], distance: value[2],
                            longitudeSpeed: speed, latitudeSpeed: (right[1]-left[1])/span,
                            distanceSpeed: (right[2]-left[2])/span)
        }
    }

    /// Evaluate bodies in input order, sharing reception and speed-sample contexts.
    public func positions(_ bodies: [Body], at instant: Instant, zodiac: Zodiac = .tropical,
                          options: PositionOptions = PositionOptions()) throws -> [Position] {
        try options.validate()
        try validateBodies(bodies, options)
        return try preparedPositions(bodies, instant, zodiac, options)
    }

    /// Evaluate one body at ordered instants with common conventions.
    public func positionSeries(_ body: Body, at instants: [Instant], zodiac: Zodiac = .tropical,
                               options: PositionOptions = PositionOptions()) throws -> [Position] {
        try options.validate()
        try validateBodies([body], options)
        return try instants.map { try preparedPositions([body], $0, zodiac, options)[0] }
    }

    public func position(_ body: Body, at instant: Instant, zodiac: Zodiac = .tropical,
                         options: PositionOptions = PositionOptions()) throws -> Position {
        try positions([body], at: instant, zodiac: zodiac, options: options)[0]
    }

    public func ayanamsa(_ definition: Ayanamsa, at instant: Instant) -> Double {
        definition.degrees(at: instant)
    }
}
