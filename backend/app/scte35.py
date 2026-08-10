"""Bridge to the C++ ``scte35-qc`` binary.

We shell out to the standalone parser rather than re-implementing SCTE-35 in
Python: it keeps the transport-stream code in one place, lets that binary be run
and tested on its own, and means a crash on a malformed stream stays contained
in a subprocess instead of taking the API down.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .qc.models import SplicePoint


class Scte35Error(RuntimeError):
    pass


def _resolve_bin(configured: str) -> str:
    if configured:
        return configured
    found = shutil.which("scte35-qc") or shutil.which("scte35-qc.exe")
    if not found:
        raise Scte35Error(
            "scte35-qc binary not found; build cpp/ or set DUBQC_SCTE35_BIN"
        )
    return found


def extract_splice_points(ts_path: str | Path, bin_path: str = "") -> list[SplicePoint]:
    """Run the parser on a transport stream and return its splice points."""
    exe = _resolve_bin(bin_path)
    try:
        proc = subprocess.run(
            [exe, str(ts_path)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:  # pragma: no cover
        raise Scte35Error(f"scte35-qc failed to run: {e}") from e
    if proc.returncode != 0:
        raise Scte35Error(proc.stderr.strip() or "scte35-qc exited non-zero")

    data = json.loads(proc.stdout)
    points = []
    for sp in data.get("splice_points", []):
        if not sp.get("has_pts"):
            continue  # immediate/cancel splices carry no usable time
        points.append(SplicePoint(
            pts_seconds=float(sp["pts_seconds"]),
            command=sp.get("command", "splice_insert"),
            event_id=sp.get("event_id"),
            out_of_network=sp.get("out_of_network"),
        ))
    return points
