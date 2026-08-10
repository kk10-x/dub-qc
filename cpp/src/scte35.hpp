// SCTE-35 splice_info_section parsing (ANSI/SCTE 35).
//
// Only the two commands that carry a usable insertion time are decoded:
// splice_insert (0x05) and time_signal (0x06). Everything else is reported by
// type but without a PTS, which is all the QC layer needs.
#pragma once

#include <cstdint>
#include <string>

namespace scte35 {

// The 90 kHz clock SCTE-35 / MPEG-2 timestamps are measured in.
constexpr double kPtsClockHz = 90000.0;
constexpr uint64_t kPtsModulo = 1ULL << 33;  // 33-bit wrap

struct SpliceEvent {
    std::string command;        // "splice_insert" | "time_signal" | "other"
    uint8_t command_type = 0;   // raw splice_command_type

    bool has_event_id = false;  // splice_insert only
    uint32_t event_id = 0;

    bool has_out_of_network = false;  // splice_insert only
    bool out_of_network = false;      // true == start of ad avail

    bool has_pts = false;       // false for immediate splices / cancels
    uint64_t pts = 0;           // 90 kHz ticks, pts_adjustment already applied

    double pts_seconds() const { return static_cast<double>(pts) / kPtsClockHz; }
};

// Parse one splice_info_section (starting at table_id 0xFC) into `out`.
// Returns false if the buffer is not a well-formed SCTE-35 section.
bool parse_section(const uint8_t* data, size_t len, SpliceEvent& out);

}  // namespace scte35
