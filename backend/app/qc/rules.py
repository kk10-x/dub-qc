"""The QC rules.

Each rule is a small, self-contained class with a ``name`` and a ``check`` that
returns findings. New rules register themselves via ``@register`` and the engine
runs whatever is in the registry — the same pluggable shape as a linter's rule
set, so adding a check is one class, not a rewrite.
"""

from __future__ import annotations

from itertools import pairwise

from .models import Finding, Segment, Severity, SplicePoint

# ---- registry ---------------------------------------------------------------

_REGISTRY: list[Rule] = []


class Rule:
    name: str = ""
    title: str = ""

    def check(self, segments: list[Segment], splices: list[SplicePoint], cfg) -> list[Finding]:
        raise NotImplementedError


def register(cls: type[Rule]) -> type[Rule]:
    _REGISTRY.append(cls())
    return cls


def all_rules() -> list[Rule]:
    return list(_REGISTRY)


# ---- rules ------------------------------------------------------------------


@register
class TimingDrift(Rule):
    name = "timing-drift"
    title = "Dub start drifts from the original line"

    def check(self, segments, splices, cfg):
        out = []
        for s in segments:
            drift = s.dub_start - s.source_start
            if abs(drift) > cfg.drift_tolerance_s:
                out.append(Finding(
                    self.name, Severity.FAIL, s.id, s.dub_start,
                    f"dub starts {drift:+.2f}s off the original line "
                    f"(tolerance ±{cfg.drift_tolerance_s:.2f}s)",
                ))
        return out


@register
class ShotOverflow(Rule):
    name = "shot-overflow"
    title = "Dub audio is longer than its on-screen window"

    def check(self, segments, splices, cfg):
        out = []
        for s in segments:
            over = s.audio_duration - s.source_window
            if over > cfg.overflow_slack_s:
                out.append(Finding(
                    self.name, Severity.FAIL, s.id, s.dub_start,
                    f"dub runs {over:.2f}s past the {s.source_window:.2f}s shot "
                    f"({s.audio_duration:.2f}s of audio)",
                ))
        return out


@register
class SpeakingRate(Rule):
    name = "speaking-rate"
    title = "Dub is spoken too fast to sound natural"

    def check(self, segments, splices, cfg):
        out = []
        for s in segments:
            if s.audio_duration <= 0:
                continue
            cps = len(s.translated_text) / s.audio_duration
            if cps > cfg.speaking_rate_max_cps:
                out.append(Finding(
                    self.name, Severity.WARN, s.id, s.dub_start,
                    f"{cps:.1f} chars/s exceeds {cfg.speaking_rate_max_cps:.0f} "
                    f"chars/s — likely rushed delivery",
                ))
        return out


@register
class Overlap(Rule):
    name = "overlap"
    title = "Dub audio collides with the next line"

    def check(self, segments, splices, cfg):
        out = []
        ordered = sorted(segments, key=lambda s: s.dub_start)
        for cur, nxt in pairwise(ordered):
            over = cur.dub_end - nxt.dub_start
            if over > cfg.overflow_slack_s:
                out.append(Finding(
                    self.name, Severity.FAIL, cur.id, nxt.dub_start,
                    f"dub runs {over:.2f}s into line #{nxt.id}",
                ))
        return out


@register
class Scte35Collision(Rule):
    """The headline rule: a dubbed line whose audio spans an SCTE-35 splice
    point will be sliced mid-sentence when the ad break is inserted. No dub
    *generator* checks this — it needs the transport stream's ad markers."""

    name = "scte35-ad-break"
    title = "Dub crosses an SCTE-35 ad-break splice point"

    def check(self, segments, splices, cfg):
        out = []
        for sp in splices:
            t = sp.pts_seconds
            for s in segments:
                if s.dub_start < t < s.dub_end:
                    tail = s.dub_end - t
                    out.append(Finding(
                        self.name, Severity.FAIL, s.id, t,
                        f"dub crosses ad splice at {t:.2f}s "
                        f"(event {sp.event_id}) — {tail:.2f}s of dialogue would be "
                        f"cut off when the break rolls",
                    ))
        return out
