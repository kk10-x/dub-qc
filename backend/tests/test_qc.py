"""QC engine tests: each planted defect in the mock fires its rule, and clean
segments stay clean."""

from __future__ import annotations

from app.config import Settings
from app.qc import run_qc
from app.qc.models import Segment, SplicePoint
from app.samples import mock_segments

CFG = Settings()


def _by_rule(findings):
    out: dict[str, list] = {}
    for f in findings:
        out.setdefault(f.rule, []).append(f)
    return out


def test_mock_fires_every_rule_once():
    segs = mock_segments()
    splices = [SplicePoint(pts_seconds=30.0), SplicePoint(pts_seconds=90.0, event_id=1002),
               SplicePoint(pts_seconds=150.0)]
    report = run_qc(segs, splices, CFG, language="es")
    by = _by_rule(report.findings)

    assert [f.segment_id for f in by["shot-overflow"]] == [3]
    assert [f.segment_id for f in by["timing-drift"]] == [4]
    assert [f.segment_id for f in by["overlap"]] == [7]
    assert [f.segment_id for f in by["speaking-rate"]] == [9]
    # Only the 90.0s splice has a segment crossing it.
    ad = by["scte35-ad-break"]
    assert len(ad) == 1
    assert ad[0].segment_id == 10
    assert abs(ad[0].at_seconds - 90.0) < 1e-6


def test_clean_segment_has_no_findings():
    seg = Segment(id=1, source_start=0.0, source_end=3.0, dub_start=0.0,
                  translated_text="Hola mundo.", audio_duration=2.5)
    report = run_qc([seg], [], CFG)
    assert report.findings == []
    assert report.failed == 0


def test_splice_in_gap_is_not_flagged():
    seg = Segment(id=1, source_start=0.0, source_end=3.0, dub_start=0.0,
                  translated_text="Hola.", audio_duration=2.0)
    # Splice at 10s, well after the dub ends — no collision.
    report = run_qc([seg], [SplicePoint(pts_seconds=10.0)], CFG)
    assert all(f.rule != "scte35-ad-break" for f in report.findings)
