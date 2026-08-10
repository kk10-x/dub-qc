"""API smoke tests against the mock path (no key, no network)."""

from __future__ import annotations

import os

os.environ["DUBQC_MOCK"] = "true"

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_config_reports_mock():
    body = client.get("/api/config").json()
    assert body["mock"] is True
    assert body["live_enabled"] is False


def test_rules_listed():
    names = {r["name"] for r in client.get("/api/rules").json()}
    assert "scte35-ad-break" in names


def test_analyze_returns_findings_and_audio():
    report = client.post("/api/analyze").json()
    assert report["live"] is False
    assert report["failed"] >= 1
    rules = {f["rule"] for f in report["findings"]}
    # SCTE-35 collision requires the C++ binary; assert on the pure-Python rules
    # so this test passes even where scte35-qc isn't built.
    assert {"shot-overflow", "timing-drift", "overlap"} <= rules

    audio = client.get("/api/audio")
    assert audio.status_code == 200
    assert audio.headers["content-type"] == "audio/wav"
