"""Run every registered rule over a dub and collect the findings."""

from __future__ import annotations

from .models import Report, Segment, SplicePoint
from .rules import all_rules


def run_qc(
    segments: list[Segment],
    splices: list[SplicePoint],
    cfg,
    *,
    language: str = "",
) -> Report:
    findings = []
    for rule in all_rules():
        findings.extend(rule.check(segments, splices, cfg))
    # Stable, reviewable order: worst first, then by timeline position.
    findings.sort(key=lambda f: (f.severity.value, f.at_seconds))

    duration = max((s.dub_end for s in segments), default=0.0)
    duration = max(duration, max((sp.pts_seconds for sp in splices), default=0.0))
    return Report(
        segments=list(segments),
        splice_points=list(splices),
        findings=findings,
        duration=duration,
        language=language,
    )
