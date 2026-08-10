"""Offline dub upstream — no network, deterministic, defects planted on purpose."""

from __future__ import annotations

from .. import samples
from .base import DubResult


class MockDubber:
    live = False

    async def dub(self, media: bytes | None = None, ts_path: str | None = None) -> DubResult:
        segments = samples.mock_segments()
        wav = samples.synth_wav(segments)
        ts = ts_path or (str(samples.SAMPLE_TS) if samples.SAMPLE_TS.exists() else None)
        return DubResult(language="es", segments=segments, audio_wav=wav, ts_path=ts, live=False)
