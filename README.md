# Dub-QC

**Broadcast-grade QC for AI dubs — catches the dubbed lines that wouldn't survive air.**

Open-source dubbing tools *generate* dubs. Dub-QC *verifies* them — and runs the
one check none of them do: whether a dubbed line runs past an **SCTE-35 ad
break** and gets sliced mid-sentence when the break rolls.

**▶ Live demo:** https://bella.taile86535.ts.net:10000/dub-qc/ (runs in keyless demo mode; needs the host powered on)

![Dub-QC report: a QC timeline and findings table. Segment #10 straddles the SCTE-35 ad-break marker at 90s.](assets/report.png)

> Runs fully offline in **demo mode** — no API key. The bundled sample dub ships
> with deliberate defects and a real transport stream, so the report lights up
> on first click.

## Tech stack

- **SCTE-35 / media:** standalone **C++** [`scte35-qc`](cpp/) CLI (hand-rolled
  MPEG-TS demux + `splice_info_section` parser, emits JSON), plus FFmpeg/ffprobe
  for durations on the live path
- **Backend:** Python, FastAPI, a pure-Python pluggable QC rule engine
- **Dubbing:** ElevenLabs Dubbing API (create → poll → resource), with a real +
  mock upstream toggle
- **Frontend:** React, Vite, wavesurfer.js, GSAP (animation), Fira Code / Fira Sans
- **Infra:** Docker (multi-stage), GitHub Actions CI

## Architecture

An input video is dubbed through the ElevenLabs Dubbing API (`create → poll →
resource`), which returns per-segment timing and translated text. In parallel,
the C++ `scte35-qc` binary parses the source transport stream and prints its
SCTE-35 splice points as JSON; the Python service shells out to it and reads the
result. A pluggable rule engine runs over the combined segment set and emits
findings, which the React UI renders on a wavesurfer waveform (green/red
regions + ad-break markers) alongside a findings table.

Two design choices worth calling out:

- **SCTE-35 lives in a separate C++ binary, not in Python.** It keeps the
  transport-stream code in one place, runs standalone on any `.ts` file, and
  fails in isolation instead of taking the API down.
- **It's a QC *report* tool, not a dubbing pipeline** — batch, in-memory,
  single-user by design. That's what keeps it small and sharp.

## Key features

- **SCTE-35 ad-break collision detection** — flags any dubbed line whose audio
  crosses a splice point (the differentiator; no dub generator checks this)
- **Core QC rules** — timing drift, shot overflow, speaking-rate spikes, and
  segment overlap, each with a timecode and a plain-English explanation
- **SMPTE-timecoded timeline** — wavesurfer waveform with per-segment pass/fail
  regions, SCTE-35 markers (colliding breaks drawn red), and a two-lane
  source-vs-dub view that makes drift and overflow visible at a glance
- **Linked report** — click a finding to seek and highlight its segment; adjust
  QC thresholds live with sliders and re-run
- **Export a QC sheet** — JSON, CSV, or a printable pass/fail sheet
- **Keyless demo mode** — bundled dub with one planted defect per rule + a
  generated `sample.ts` carrying real SCTE-35 cues
- **Auto API docs** at `/docs`, light/dark themes, and offline-bundled fonts

## Run it

Docker (serves the API + UI on one port, mock mode by default):

```bash
docker compose up --build   # then open http://localhost:8160
```

Set `DUBQC_ELEVENLABS_API_KEY` (and upload a media file + its transport stream)
to QC a real dub instead of the sample.

### Local dev

```bash
# 1. the C++ SCTE-35 parser
cmake -S cpp -B cpp/build -DCMAKE_BUILD_TYPE=Release && cmake --build cpp/build

# 2. backend  (http://localhost:8000, auto-reloads)
cd backend && pip install -e ".[dev]"
DUBQC_MOCK=true DUBQC_SCTE35_BIN=../cpp/build/scte35-qc uvicorn app.main:app --reload

# 3. frontend (http://localhost:5173, proxies /api to :8000)
cd frontend && npm install && npm run dev
```

Regenerate the sample transport stream:

```bash
python tools/make_sample_ts.py backend/app/samples/sample.ts
```

## Tests

```bash
cd backend && pytest        # QC engine + API (mock path, no key/network)
cpp/build/scte35-qc backend/app/samples/sample.ts   # parser smoke test
```

## Why I built this

I worked on the video encoder at **Dish Network** (SCTE-35, FFmpeg, HEVC).
Dub-QC applies that broadcast-QC discipline to AI dubbing — the SCTE-35 ad-break
rule is the check that pipeline-style dubbing tools structurally miss, because
it needs the ad markers in the transport stream, not just the audio.
