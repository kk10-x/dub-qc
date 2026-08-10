// scte35-qc: read an MPEG-TS file, print its SCTE-35 splice points as JSON.
//
//   scte35-qc <input.ts>
//
// Output (stdout):
//   {"source":"clip.ts","clock_hz":90000,"splice_points":[
//      {"command":"splice_insert","command_type":5,"event_id":1001,
//       "out_of_network":true,"has_pts":true,"pts":8100000,"pts_seconds":90.0}, ...]}
//
// Kept a standalone binary on purpose: it runs on any transport stream with no
// Python, and the Dub-QC service just shells out to it and reads this JSON.
#include <cstdio>
#include <iostream>
#include <string>

#include "scte35.hpp"
#include "ts.hpp"

namespace {

void print_json(const std::string& source,
                const std::vector<scte35::SpliceEvent>& events) {
    std::printf("{\"source\":\"");
    for (char c : source) {  // minimal JSON string escaping
        if (c == '"' || c == '\\') std::printf("\\%c", c);
        else if (c == '\n') std::printf("\\n");
        else std::printf("%c", c);
    }
    std::printf("\",\"clock_hz\":%d,\"splice_points\":[",
                static_cast<int>(scte35::kPtsClockHz));
    for (size_t i = 0; i < events.size(); ++i) {
        const auto& e = events[i];
        std::printf("%s{\"command\":\"%s\",\"command_type\":%u",
                    i ? "," : "", e.command.c_str(), e.command_type);
        if (e.has_event_id) std::printf(",\"event_id\":%u", e.event_id);
        if (e.has_out_of_network)
            std::printf(",\"out_of_network\":%s", e.out_of_network ? "true" : "false");
        std::printf(",\"has_pts\":%s", e.has_pts ? "true" : "false");
        if (e.has_pts)
            std::printf(",\"pts\":%llu,\"pts_seconds\":%.6f",
                        static_cast<unsigned long long>(e.pts), e.pts_seconds());
        std::printf("}");
    }
    std::printf("]}\n");
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 2) {
        std::fprintf(stderr, "usage: %s <input.ts>\n", argv[0]);
        return 2;
    }
    const std::string path = argv[1];
    try {
        auto events = ts::extract_from_file(path);
        print_json(path, events);
    } catch (const std::exception& e) {
        std::fprintf(stderr, "error: %s\n", e.what());
        return 1;
    }
    return 0;
}
