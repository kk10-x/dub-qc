"""Pydantic response models — also what powers the auto docs at /docs."""

from __future__ import annotations

from pydantic import BaseModel

from .qc.models import Report


class SegmentOut(BaseModel):
    id: int
    source_start: float
    source_end: float
    dub_start: float
    dub_end: float
    audio_duration: float
    translated_text: str
    speaker: str


class SplicePointOut(BaseModel):
    pts_seconds: float
    command: str
    event_id: int | None = None
    out_of_network: bool | None = None


class FindingOut(BaseModel):
    rule: str
    severity: str
    segment_id: int | None
    at_seconds: float
    message: str


class ReportOut(BaseModel):
    language: str
    duration: float
    live: bool
    failed: int
    warned: int
    segments: list[SegmentOut]
    splice_points: list[SplicePointOut]
    findings: list[FindingOut]


def report_to_out(report: Report, *, live: bool) -> ReportOut:
    return ReportOut(
        language=report.language,
        duration=report.duration,
        live=live,
        failed=report.failed,
        warned=report.warned,
        segments=[
            SegmentOut(
                id=s.id, source_start=s.source_start, source_end=s.source_end,
                dub_start=s.dub_start, dub_end=s.dub_end,
                audio_duration=s.audio_duration, translated_text=s.translated_text,
                speaker=s.speaker,
            )
            for s in report.segments
        ],
        splice_points=[
            SplicePointOut(
                pts_seconds=sp.pts_seconds, command=sp.command,
                event_id=sp.event_id, out_of_network=sp.out_of_network,
            )
            for sp in report.splice_points
        ],
        findings=[
            FindingOut(
                rule=f.rule, severity=f.severity.value, segment_id=f.segment_id,
                at_seconds=f.at_seconds, message=f.message,
            )
            for f in report.findings
        ],
    )


class RuleOut(BaseModel):
    name: str
    title: str
