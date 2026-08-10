"""Core QC data model: segments in, findings out.

A ``Segment`` is one dubbed line as ElevenLabs returns it, enriched with the
*measured* duration of the rendered dub audio. ``source_*`` is the original
line's on-screen window; ``dub_*`` is where the dub is placed. The gap between
them — and whether the dub audio still fits — is what the rules judge.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    FAIL = "fail"   # would not pass broadcast QC
    WARN = "warn"   # airable but flagged
    PASS = "pass"


@dataclass
class Segment:
    id: int
    source_start: float      # original line window (seconds)
    source_end: float
    dub_start: float         # where the dub is placed (seconds)
    translated_text: str
    audio_duration: float    # measured length of the rendered dub (seconds)
    speaker: str = ""

    @property
    def dub_end(self) -> float:
        """When the dub audio actually stops, given where it was placed."""
        return self.dub_start + self.audio_duration

    @property
    def source_window(self) -> float:
        return self.source_end - self.source_start


@dataclass
class SplicePoint:
    pts_seconds: float
    command: str = "splice_insert"
    event_id: int | None = None
    out_of_network: bool | None = None


@dataclass
class Finding:
    rule: str
    severity: Severity
    segment_id: int | None
    at_seconds: float
    message: str


@dataclass
class Report:
    segments: list[Segment] = field(default_factory=list)
    splice_points: list[SplicePoint] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    duration: float = 0.0
    language: str = ""

    @property
    def failed(self) -> int:
        return sum(1 for f in self.findings if f.severity is Severity.FAIL)

    @property
    def warned(self) -> int:
        return sum(1 for f in self.findings if f.severity is Severity.WARN)
