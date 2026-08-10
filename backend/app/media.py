"""Thin ffprobe wrapper for measuring real media durations.

Used on the live path to get the true length of a rendered dub segment (what a
dub *actually* sounds like, not what the API claims). The mock path supplies its
own measured durations, so this is only exercised with a real key + ffmpeg
present.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


class MediaError(RuntimeError):
    pass


def ffprobe_available() -> bool:
    return shutil.which("ffprobe") is not None


def duration_seconds(path: str | Path) -> float:
    """Return the duration of an audio/video file via ffprobe."""
    exe = shutil.which("ffprobe")
    if not exe:
        raise MediaError("ffprobe not found on PATH")
    proc = subprocess.run(
        [exe, "-v", "error", "-show_entries", "format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, timeout=30, check=False,
    )
    if proc.returncode != 0:
        raise MediaError(proc.stderr.strip() or "ffprobe failed")
    fmt = json.loads(proc.stdout).get("format", {})
    return float(fmt.get("duration", 0.0))
