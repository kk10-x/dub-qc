"""FastAPI entrypoint: health, config, rules, analyze, and audio."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import settings
from .qc import run_qc
from .qc.models import SplicePoint
from .qc.rules import all_rules
from .schemas import ReportOut, RuleOut, report_to_out
from .scte35 import Scte35Error, extract_splice_points
from .upstream import ElevenLabsDubber, MockDubber

app = FastAPI(
    title="dub-qc",
    version=__version__,
    summary="Broadcast-grade QC for AI dubs — including SCTE-35 ad-break collisions",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory, single-session: the last analyzed dub's audio, served for the
# waveform. A real deployment would key this per job; v1 is a single-user demo.
_LAST_AUDIO: dict[str, bytes] = {}


def _make_dubber():
    return MockDubber() if settings.use_mock else ElevenLabsDubber()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/api/config")
def config() -> dict:
    """Non-secret config the frontend needs to render sensible defaults."""
    return {
        "live_enabled": settings.live_enabled,
        "mock": settings.use_mock,
        "target_lang": settings.target_lang,
        "thresholds": {
            "drift_tolerance_s": settings.drift_tolerance_s,
            "speaking_rate_max_cps": settings.speaking_rate_max_cps,
            "overflow_slack_s": settings.overflow_slack_s,
        },
    }


@app.get("/api/rules", response_model=list[RuleOut])
def rules() -> list[RuleOut]:
    """The QC rule set, for the UI legend."""
    return [RuleOut(name=r.name, title=r.title) for r in all_rules()]


def _effective_cfg(
    drift_tolerance_s: float | None,
    speaking_rate_max_cps: float | None,
    overflow_slack_s: float | None,
) -> SimpleNamespace:
    """QC thresholds for one request: slider overrides on top of the defaults."""
    return SimpleNamespace(
        drift_tolerance_s=drift_tolerance_s if drift_tolerance_s is not None
        else settings.drift_tolerance_s,
        speaking_rate_max_cps=speaking_rate_max_cps if speaking_rate_max_cps is not None
        else settings.speaking_rate_max_cps,
        overflow_slack_s=overflow_slack_s if overflow_slack_s is not None
        else settings.overflow_slack_s,
    )


@app.post("/api/analyze", response_model=ReportOut)
async def analyze(
    file: UploadFile | None = None,
    ts: UploadFile | None = None,
    drift_tolerance_s: float | None = Form(default=None),
    speaking_rate_max_cps: float | None = Form(default=None),
    overflow_slack_s: float | None = Form(default=None),
) -> ReportOut:
    """Dub the input (or the bundled sample in mock mode), extract SCTE-35
    splice points, run the QC engine with the given thresholds, and return the
    report."""
    media = await file.read() if file is not None else None
    ts_path = None
    if ts is not None:
        # Persist the uploaded transport stream so the C++ binary can read it.
        tmp = Path(tempfile.gettempdir()) / f"dubqc-upload-{os.getpid()}.ts"
        tmp.write_bytes(await ts.read())
        ts_path = str(tmp)

    dubber = _make_dubber()
    try:
        dub = await dubber.dub(media=media, ts_path=ts_path)
    except Exception as e:  # upstream/network failure -> 502
        raise HTTPException(status_code=502, detail=f"dubbing failed: {e}") from e

    splices: list[SplicePoint] = []
    if dub.ts_path:
        try:
            splices = extract_splice_points(dub.ts_path, settings.scte35_bin)
        except Scte35Error as e:
            # SCTE-35 is one rule of several; don't fail the whole report.
            splices = []
            app.state.scte35_warning = str(e)

    cfg = _effective_cfg(drift_tolerance_s, speaking_rate_max_cps, overflow_slack_s)
    report = run_qc(dub.segments, splices, cfg, language=dub.language)
    _LAST_AUDIO["wav"] = dub.audio_wav
    return report_to_out(report, live=dub.live)


@app.get("/api/audio")
def audio() -> Response:
    """The rendered dub audio for the most recent analysis (WAV)."""
    wav = _LAST_AUDIO.get("wav")
    if not wav:
        raise HTTPException(status_code=404, detail="run /api/analyze first")
    return Response(content=wav, media_type="audio/wav")


# Serve the built SPA in the container image (static_dir populated at build).
if settings.static_dir and os.path.isdir(settings.static_dir):
    app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="static")
