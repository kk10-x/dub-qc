// A small MPEG-2 Transport Stream demuxer, scoped to exactly what SCTE-35
// extraction needs: walk 188-byte packets, follow PAT -> PMT to find the
// SCTE-35 elementary stream (stream_type 0x86), reassemble its sections, and
// hand each one to the SCTE-35 parser.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "scte35.hpp"

namespace ts {

constexpr int kPacketSize = 188;
constexpr uint8_t kSyncByte = 0x47;
constexpr uint8_t kStreamTypeScte35 = 0x86;

// Read a whole .ts file and return every SCTE-35 splice event found, in file
// order. Throws std::runtime_error on unreadable input.
std::vector<scte35::SpliceEvent> extract_from_file(const std::string& path);

}  // namespace ts
