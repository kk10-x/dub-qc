#include "scte35.hpp"

namespace scte35 {
namespace {

// Minimal MSB-first bit reader over a byte buffer.
class BitReader {
   public:
    BitReader(const uint8_t* data, size_t len) : data_(data), bits_(len * 8) {}

    uint64_t read(int n) {
        uint64_t v = 0;
        for (int i = 0; i < n; ++i) {
            v = (v << 1) | bit();
        }
        return v;
    }

    void skip(int n) { pos_ += n; }
    bool overrun() const { return pos_ > bits_; }

   private:
    uint32_t bit() {
        if (pos_ >= bits_) {
            pos_++;
            return 0;
        }
        uint32_t b = (data_[pos_ >> 3] >> (7 - (pos_ & 7))) & 1U;
        pos_++;
        return b;
    }

    const uint8_t* data_;
    size_t bits_;
    size_t pos_ = 0;
};

// splice_time(): an optional 33-bit PTS. Returns true and sets `pts` when a
// time is specified.
bool read_splice_time(BitReader& r, uint64_t& pts) {
    bool time_specified = r.read(1);
    if (!time_specified) {
        r.skip(7);  // reserved
        return false;
    }
    r.skip(6);  // reserved
    pts = r.read(33);
    return true;
}

}  // namespace

bool parse_section(const uint8_t* data, size_t len, SpliceEvent& out) {
    if (len < 15 || data[0] != 0xFC) {
        return false;
    }

    BitReader r(data, len);
    r.skip(8);   // table_id (0xFC, already checked)
    r.skip(1);   // section_syntax_indicator
    r.skip(1);   // private_indicator
    r.skip(2);   // reserved
    r.skip(12);  // section_length
    r.skip(8);   // protocol_version
    bool encrypted = r.read(1);
    r.skip(6);   // encryption_algorithm
    uint64_t pts_adjustment = r.read(33);
    r.skip(8);   // cw_index
    r.skip(12);  // tier
    r.skip(12);  // splice_command_length
    uint8_t command_type = static_cast<uint8_t>(r.read(8));

    out = SpliceEvent{};
    out.command_type = command_type;

    // Encrypted payloads can't be parsed further; report the type only.
    if (encrypted) {
        out.command = "other";
        return true;
    }

    if (command_type == 0x05) {  // splice_insert
        out.command = "splice_insert";
        out.has_event_id = true;
        out.event_id = static_cast<uint32_t>(r.read(32));
        bool cancel = r.read(1);
        r.skip(7);  // reserved
        if (!cancel) {
            bool out_of_network = r.read(1);
            bool program_splice = r.read(1);
            r.skip(1);  // duration_flag (break_duration not needed for QC)
            bool splice_immediate = r.read(1);
            r.skip(4);  // reserved
            out.has_out_of_network = true;
            out.out_of_network = out_of_network;
            if (program_splice && !splice_immediate) {
                uint64_t pts = 0;
                if (read_splice_time(r, pts)) {
                    out.has_pts = true;
                    out.pts = (pts + pts_adjustment) % kPtsModulo;
                }
            }
        }
    } else if (command_type == 0x06) {  // time_signal
        out.command = "time_signal";
        uint64_t pts = 0;
        if (read_splice_time(r, pts)) {
            out.has_pts = true;
            out.pts = (pts + pts_adjustment) % kPtsModulo;
        }
    } else {
        out.command = "other";
    }

    return !r.overrun();
}

}  // namespace scte35
