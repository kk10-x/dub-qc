#include "ts.hpp"

#include <cstdio>
#include <fstream>
#include <map>
#include <set>
#include <stdexcept>

namespace ts {
namespace {

uint16_t read_pid(const uint8_t* pkt) {
    return static_cast<uint16_t>(((pkt[1] & 0x1F) << 8) | pkt[2]);
}

// Return a pointer to the section payload of a PSI packet and its length,
// honouring the adaptation field and the pointer_field on unit-start packets.
const uint8_t* section_payload(const uint8_t* pkt, size_t& out_len) {
    bool payload_start = pkt[1] & 0x40;
    uint8_t afc = (pkt[3] >> 4) & 0x03;
    int offset = 4;
    if (afc == 0x02 || afc == 0x03) {  // adaptation field present
        int af_len = pkt[4];
        offset += 1 + af_len;
    }
    if (afc == 0x02 || offset >= kPacketSize) {  // adaptation only / no payload
        out_len = 0;
        return nullptr;
    }
    if (payload_start) {
        int pointer_field = pkt[offset];
        offset += 1 + pointer_field;
    }
    if (offset >= kPacketSize) {
        out_len = 0;
        return nullptr;
    }
    out_len = kPacketSize - offset;
    return pkt + offset;
}

}  // namespace

std::vector<scte35::SpliceEvent> extract_from_file(const std::string& path) {
    std::ifstream f(path, std::ios::binary);
    if (!f) {
        throw std::runtime_error("cannot open transport stream: " + path);
    }

    std::set<uint16_t> pmt_pids;
    std::set<uint16_t> scte_pids;
    std::vector<scte35::SpliceEvent> events;

    uint8_t pkt[kPacketSize];
    while (f.read(reinterpret_cast<char*>(pkt), kPacketSize)) {
        if (pkt[0] != kSyncByte) {
            // Attempt to resync to the next sync byte.
            f.seekg(-(kPacketSize - 1), std::ios::cur);
            continue;
        }
        uint16_t pid = read_pid(pkt);

        if (pid == 0x0000) {  // PAT
            size_t len = 0;
            const uint8_t* sec = section_payload(pkt, len);
            if (!sec || len < 8 || sec[0] != 0x00) continue;
            int section_length = ((sec[1] & 0x0F) << 8) | sec[2];
            int end = std::min<int>(3 + section_length - 4, static_cast<int>(len));
            for (int i = 8; i + 4 <= end; i += 4) {
                uint16_t program = (sec[i] << 8) | sec[i + 1];
                uint16_t map_pid = ((sec[i + 2] & 0x1F) << 8) | sec[i + 3];
                if (program != 0) pmt_pids.insert(map_pid);
            }
        } else if (pmt_pids.count(pid)) {  // PMT
            size_t len = 0;
            const uint8_t* sec = section_payload(pkt, len);
            if (!sec || len < 12 || sec[0] != 0x02) continue;
            int section_length = ((sec[1] & 0x0F) << 8) | sec[2];
            int prog_info_len = ((sec[10] & 0x0F) << 8) | sec[11];
            int i = 12 + prog_info_len;
            int end = std::min<int>(3 + section_length - 4, static_cast<int>(len));
            while (i + 5 <= end) {
                uint8_t stream_type = sec[i];
                uint16_t es_pid = ((sec[i + 1] & 0x1F) << 8) | sec[i + 2];
                int es_info_len = ((sec[i + 3] & 0x0F) << 8) | sec[i + 4];
                if (stream_type == kStreamTypeScte35) scte_pids.insert(es_pid);
                i += 5 + es_info_len;
            }
        } else if (scte_pids.count(pid)) {  // SCTE-35 section carriage
            size_t len = 0;
            const uint8_t* sec = section_payload(pkt, len);
            if (!sec || len == 0) continue;
            // SCTE-35 sections fit comfortably in one packet in practice.
            scte35::SpliceEvent ev;
            if (scte35::parse_section(sec, len, ev)) events.push_back(ev);
        }
    }

    return events;
}

}  // namespace ts
