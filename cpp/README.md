# scte35-qc

A standalone C++ command-line tool that extracts SCTE-35 splice points from an
MPEG-2 Transport Stream and prints them as JSON. No dependencies beyond the C++
standard library.

It walks 188-byte TS packets, follows PAT → PMT to find the SCTE-35 elementary
stream (`stream_type 0x86`), reassembles its sections, and decodes each
`splice_info_section` — currently `splice_insert` (0x05) and `time_signal`
(0x06), which are the commands that carry a usable insertion PTS.

Dub-QC shells out to this binary rather than embedding a parser, so the
transport-stream logic can be built, tested, and run on its own.

## Build

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
```

## Use

```bash
./build/scte35-qc path/to/stream.ts
```

```json
{"source":"stream.ts","clock_hz":90000,"splice_points":[
  {"command":"splice_insert","command_type":5,"event_id":1002,
   "out_of_network":true,"has_pts":true,"pts":8100000,"pts_seconds":90.000000}]}
```

`pts_seconds` is the splice point on the 90 kHz clock, with `pts_adjustment`
already applied.
