"""Common interface for a dubbing upstream.

The real ElevenLabs client and the offline mock expose the same surface and both
return a ``DubResult`` (placed segments + rendered audio + the source transport
stream, if any). The API route can't tell them apart, which is what lets the
whole tool run with no API key.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from ..qc.models import Segment


@dataclass
class DubResult:
    language: str
    segments: list[Segment]
    audio_wav: bytes                 # rendered dub, WAV bytes (powers the waveform)
    ts_path: str | None = None       # source transport stream for SCTE-35, if any
    live: bool = False


@runtime_checkable
class Dubber(Protocol):
    #: False for the mock; surfaced to the client so the UI can badge "demo".
    live: bool

    async def dub(self, media: bytes | None = None, ts_path: str | None = None) -> DubResult:
        """Produce (or fetch) a dub and return placed segments + audio."""
        ...
