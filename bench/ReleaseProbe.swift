// SPDX-License-Identifier: MIT
import Foundation
import Nirayana
#if canImport(Darwin)
import Darwin
#endif

private func residentBytes() -> UInt64? {
#if canImport(Darwin)
    var info = mach_task_basic_info_data_t()
    var count = mach_msg_type_number_t(MemoryLayout<mach_task_basic_info_data_t>.size / MemoryLayout<natural_t>.size)
    let status = withUnsafeMutablePointer(to: &info) { pointer in
        pointer.withMemoryRebound(to: integer_t.self, capacity: Int(count)) {
            task_info(mach_task_self_, task_flavor_t(MACH_TASK_BASIC_INFO), $0, &count)
        }
    }
    return status == KERN_SUCCESS ? UInt64(info.resident_size) : nil
#else
    return nil
#endif
}

func storageProbe(url: URL) throws {
    let before = residentBytes()
    let ephemeris = try Ephemeris(url: url)
    let instant = try Instant(ut: 2451545.0)
    let position = try ephemeris.position(.moon, at: instant)
    let after = residentBytes()
    var result: [String: Any] = ["coefficient_bytes": ephemeris.kernel.storageByteCount,
                               "segments": ephemeris.kernel.segments.count,
                               "storage": "immutable copy, not memory-mapped", "checksum": position.longitude]
    if let before, let after {
        result["resident_before_bytes"] = before
        result["resident_after_bytes"] = after
        result["resident_growth_bytes"] = Int64(after) - Int64(before)
    }
    withExtendedLifetime(ephemeris) {
        let data = try! JSONSerialization.data(withJSONObject: result, options: [.sortedKeys])
        print(String(decoding: data, as: UTF8.self))
    }
}
