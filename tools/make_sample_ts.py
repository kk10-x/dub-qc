#!/usr/bin/env python3
"""Synthesize a tiny, valid MPEG-TS file carrying SCTE-35 splice_insert cues.

This is the keyless demo fixture: it lets the C++ `scte35-qc` binary (and real
tools like threefive/ffmpeg) parse actual splice points without anyone needing a
capture from a broadcast encoder. The cues are placed at PTS values chosen so
one dubbed segment in the mock dub straddles a splice point (the headline QC
failure).

    python tools/make_sample_ts.py backend/app/samples/sample.ts

Streams laid out:
    PID 0x0000  PAT   -> program 1 on PMT PID 0x0100
    PID 0x0100  PMT   -> SCTE-35 stream (type 0x86) on PID 0x01F0
    PID 0x01F0  SCTE-35 splice_insert sections
"""

from __future__ import annotations

import sys

PACKET = 188
SYNC = 0x47
PMT_PID = 0x0100
SCTE_PID = 0x01F0
PROGRAM = 1
CLOCK_HZ = 90_000

# Splice points, in seconds. The mock dub places a segment at ~89-92s, so the
# 90.0s cue is the one a dub can bleed across.
SPLICE_POINTS_S = [30.0, 90.0, 150.0]


class BitWriter:
    """MSB-first bit accumulator, flushed to whole bytes."""

    def __init__(self) -> None:
        self._val = 0
        self._nbits = 0

    def put(self, value: int, nbits: int) -> None:
        self._val = (self._val << nbits) | (value & ((1 << nbits) - 1))
        self._nbits += nbits

    def bytes(self) -> bytes:
        assert self._nbits % 8 == 0, "bit stream is not byte-aligned"
        return self._val.to_bytes(self._nbits // 8, "big") if self._nbits else b""


def crc32_mpeg(data: bytes) -> int:
    """CRC-32/MPEG-2 (poly 0x04C11DB7, init 0xFFFFFFFF, no reflect/xorout)."""
    crc = 0xFFFFFFFF
    for byte in data:
        crc ^= byte << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
    return crc


def ts_packet(pid: int, payload: bytes, cc: int) -> bytes:
    """One payload-unit-start PSI packet, padded to 188 bytes with 0xFF."""
    header = bytes([
        SYNC,
        0x40 | (pid >> 8),      # payload_unit_start_indicator + PID high
        pid & 0xFF,             # PID low
        0x10 | (cc & 0x0F),     # payload only (afc=01) + continuity counter
    ])
    body = b"\x00" + payload    # pointer_field = 0
    body = body[:PACKET - len(header)]
    return (header + body).ljust(PACKET, b"\xff")


def psi_section(table_id: int, body_after_len: bytes) -> bytes:
    """Wrap a PSI table body with header, section_length and CRC-32."""
    section_length = len(body_after_len) + 4  # + CRC_32
    head = bytes([table_id, 0xB0 | (section_length >> 8), section_length & 0xFF])
    without_crc = head + body_after_len
    crc = crc32_mpeg(without_crc)
    return without_crc + crc.to_bytes(4, "big")


def build_pat() -> bytes:
    body = bytes([
        0x00, 0x01,             # transport_stream_id
        0xC1,                   # reserved + version 0 + current_next
        0x00, 0x00,             # section_number, last_section_number
        PROGRAM >> 8, PROGRAM & 0xFF,
        0xE0 | (PMT_PID >> 8), PMT_PID & 0xFF,
    ])
    return psi_section(0x00, body)


def build_pmt() -> bytes:
    body = bytes([
        PROGRAM >> 8, PROGRAM & 0xFF,
        0xC1,                   # reserved + version 0 + current_next
        0x00, 0x00,             # section_number, last_section_number
        0xE0 | (SCTE_PID >> 8), SCTE_PID & 0xFF,  # PCR_PID (reuse SCTE pid)
        0xF0, 0x00,             # program_info_length = 0
        0x86,                   # stream_type = SCTE-35
        0xE0 | (SCTE_PID >> 8), SCTE_PID & 0xFF,
        0xF0, 0x00,             # ES_info_length = 0
    ])
    return psi_section(0x02, body)


def build_splice_insert(event_id: int, pts_ticks: int) -> bytes:
    """A splice_info_section carrying one program-mode splice_insert."""
    cmd = BitWriter()
    cmd.put(event_id, 32)
    cmd.put(0, 1)               # splice_event_cancel_indicator
    cmd.put(0x7F, 7)            # reserved
    cmd.put(1, 1)               # out_of_network_indicator (start of avail)
    cmd.put(1, 1)               # program_splice_flag
    cmd.put(0, 1)               # duration_flag
    cmd.put(0, 1)               # splice_immediate_flag
    cmd.put(0x0F, 4)            # reserved
    cmd.put(1, 1)               # time_specified_flag
    cmd.put(0x3F, 6)            # reserved
    cmd.put(pts_ticks, 33)      # pts_time
    cmd.put(0xFFFF, 16)         # unique_program_id
    cmd.put(0, 8)               # avail_num
    cmd.put(0, 8)               # avails_expected
    command = cmd.bytes()

    hdr = BitWriter()
    hdr.put(0, 1)               # section_syntax_indicator
    hdr.put(0, 1)               # private_indicator
    hdr.put(0x3, 2)             # reserved
    section_length = 11 + len(command) + 2 + 4  # fixed fields + cmd + descr_len + CRC
    hdr.put(section_length, 12)
    hdr.put(0, 8)               # protocol_version
    hdr.put(0, 1)               # encrypted_packet
    hdr.put(0, 6)               # encryption_algorithm
    hdr.put(0, 33)              # pts_adjustment
    hdr.put(0, 8)               # cw_index
    hdr.put(0xFFF, 12)          # tier
    hdr.put(len(command), 12)   # splice_command_length
    hdr.put(0x05, 8)            # splice_command_type = splice_insert
    prefix = hdr.bytes()

    without_crc = bytes([0xFC]) + prefix + command + bytes([0x00, 0x00])  # descr_loop_len=0
    crc = crc32_mpeg(without_crc)
    return without_crc + crc.to_bytes(4, "big")


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else "sample.ts"
    packets = [ts_packet(0x0000, build_pat(), 0), ts_packet(PMT_PID, build_pmt(), 0)]
    for i, secs in enumerate(SPLICE_POINTS_S):
        section = build_splice_insert(1001 + i, int(secs * CLOCK_HZ))
        packets.append(ts_packet(SCTE_PID, section, i))
    with open(out, "wb") as f:
        f.write(b"".join(packets))
    print(f"wrote {out}: {len(packets)} packets, {len(SPLICE_POINTS_S)} splice points at {SPLICE_POINTS_S}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
