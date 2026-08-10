"""Live ElevenLabs Dubbing upstream: create -> poll -> fetch resource + audio.

Only exercised when ``DUBQC_ELEVENLABS_API_KEY`` is set; CI and the demo use the
mock. The resource schema is read defensively (``.get`` throughout) so a minor
API shape change degrades to fewer segments rather than a crash.
"""

from __future__ import annotations

import asyncio

import httpx

from ..config import settings
from ..qc.models import Segment
from .base import DubResult


class ElevenLabsError(RuntimeError):
    pass


class ElevenLabsDubber:
    live = True

    def __init__(self) -> None:
        self._base = settings.elevenlabs_base_url.rstrip("/")
        self._headers = {"xi-api-key": settings.elevenlabs_api_key}
        self._lang = settings.target_lang

    async def dub(self, media: bytes | None = None, ts_path: str | None = None) -> DubResult:
        if not media:
            raise ElevenLabsError("live dubbing requires an uploaded media file")

        async with httpx.AsyncClient(timeout=60) as client:
            dubbing_id = await self._create(client, media)
            await self._await_complete(client, dubbing_id)
            segments = await self._load_segments(client, dubbing_id)
            audio = await self._load_audio(client, dubbing_id)

        return DubResult(
            language=self._lang, segments=segments, audio_wav=audio,
            ts_path=ts_path, live=True,
        )

    async def _create(self, client: httpx.AsyncClient, media: bytes) -> str:
        resp = await client.post(
            f"{self._base}/v1/dubbing",
            headers=self._headers,
            data={"target_lang": self._lang},
            files={"file": ("input.mp4", media, "application/octet-stream")},
        )
        resp.raise_for_status()
        dubbing_id = resp.json().get("dubbing_id")
        if not dubbing_id:
            raise ElevenLabsError("no dubbing_id returned")
        return dubbing_id

    async def _await_complete(self, client: httpx.AsyncClient, dubbing_id: str) -> None:
        waited = 0.0
        while waited < settings.poll_timeout_s:
            resp = await client.get(
                f"{self._base}/v1/dubbing/{dubbing_id}", headers=self._headers
            )
            resp.raise_for_status()
            status = resp.json().get("status")
            if status == "dubbed":
                return
            if status == "failed":
                raise ElevenLabsError("dubbing failed upstream")
            await asyncio.sleep(settings.poll_interval_s)
            waited += settings.poll_interval_s
        raise ElevenLabsError("timed out waiting for dub")

    async def _load_segments(self, client: httpx.AsyncClient, dubbing_id: str) -> list[Segment]:
        resp = await client.get(
            f"{self._base}/v1/dubbing/resource/{dubbing_id}", headers=self._headers
        )
        resp.raise_for_status()
        resource = resp.json()

        segments: list[Segment] = []
        for i, seg in enumerate(resource.get("segments", []), start=1):
            start = float(seg.get("start_time", 0.0))
            end = float(seg.get("end_time", start))
            translations = seg.get("translations", {}) or {}
            translated = translations.get(self._lang) or seg.get("text", "")
            # Per-segment rendered duration isn't in the resource; the source
            # window is the honest default. Measuring the actual dub length per
            # segment (via ffprobe on sliced audio) is a documented stretch.
            segments.append(Segment(
                id=i, source_start=start, source_end=end, dub_start=start,
                translated_text=translated, audio_duration=max(end - start, 0.0),
                speaker=str(seg.get("speaker_id", "")),
            ))
        return segments

    async def _load_audio(self, client: httpx.AsyncClient, dubbing_id: str) -> bytes:
        resp = await client.get(
            f"{self._base}/v1/dubbing/{dubbing_id}/audio/{self._lang}",
            headers=self._headers,
        )
        if resp.status_code == 200:
            return resp.content
        return b""  # waveform is optional; QC still runs without it
