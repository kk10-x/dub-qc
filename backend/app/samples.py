"""The keyless demo fixture: a bundled dub with one planted defect per rule.

The point of the mock is to make the QC engine *visibly* do something with no
API key — so the segments below are deliberately imperfect. Durations are
derived from a fixed speaking rate so that "clean" lines stay clean, and each
defect is isolated to a single dimension:

    #3  shot-overflow   audio longer than its on-screen shot
    #4  timing-drift    dub placed 0.6s after the original line
    #7  overlap         dub audio runs into the next line
    #9  speaking-rate   long line squeezed below natural pacing
    #10 scte35-ad-break dub crosses the 90.0s ad splice in sample.ts
"""

from __future__ import annotations

import io
import math
import struct
from pathlib import Path

from .qc.models import Segment

SAMPLES_DIR = Path(__file__).parent / "samples"
SAMPLE_TS = SAMPLES_DIR / "sample.ts"

_WAV_RATE = 4000       # low sample rate keeps the fixture small; fine for a waveform
_CLEAN_CPS = 13.5      # natural Spanish pacing -> clean lines sit under the 17 cps rule
_RUSH_CPS = 19.0       # the planted "rushed" line

# (id, source_start, text, speaker, defect)
_SPEC: list = [
    (1, 2.0, "Bienvenidos de nuevo al programa de esta noche.", "Host", None),
    (2, 8.0, "Hoy tenemos una historia increible para ustedes.", "Host", None),
    (3, 14.0, "Nuestro invitado viaja desde muy lejos.", "Host", "overflow"),
    (4, 20.0, "Gracias por acompanarnos en directo.", "Host", "drift"),
    (5, 26.0, "La tecnologia ha cambiado por completo la industria.", "Guest", None),
    (6, 34.0, "Volvemos enseguida tras esta breve pausa.", "Host", None),
    (7, 40.0, "Este proyecto nos llevo casi tres anos enteros de trabajo.", "Guest", "overlap"),
    (8, 43.5, "Si, exactamente, y por eso es tan importante.", "Host", None),
    (9, 55.0, "Permitanme mostrarles como funciona en la practica real.", "Guest", "rate"),
    (10, 88.0, "No se vayan, porque lo que viene ahora es lo mejor.", "Host", "scte35"),
    (11, 100.0, "Despues de la pausa continuamos con mas detalles.", "Host", None),
    (12, 120.0, "Gracias de nuevo por estar con nosotros esta noche.", "Host", None),
]


def mock_segments() -> list[Segment]:
    segments: list[Segment] = []
    for (i, ss, text, speaker, defect) in _SPEC:
        rush = defect == "rate"
        dur = len(text) / (_RUSH_CPS if rush else _CLEAN_CPS)
        dub_start = ss
        window = dur + 0.5  # comfortable fit by default

        if defect == "overflow":
            window = dur - 0.6            # audio spills past the shot
        elif defect == "drift":
            dub_start = ss + 0.6          # placed late
        elif defect == "overlap":
            window = dur + 0.6            # wide shot -> isolates the overlap
        elif defect == "scte35":
            dub_start = ss + 0.2          # 88.2 + ~3.78s -> crosses 90.0s splice

        segments.append(Segment(
            id=i, source_start=ss, source_end=ss + window, dub_start=dub_start,
            translated_text=text, audio_duration=round(dur, 3), speaker=speaker,
        ))
    return segments


def synth_wav(segments: list[Segment], tail: float = 2.0) -> bytes:
    """A small deterministic WAV that is loud during speech, quiet between —
    enough for wavesurfer to draw a plausible dialogue waveform offline."""
    duration = max((s.dub_end for s in segments), default=0.0) + tail
    n = int(duration * _WAV_RATE)
    frames = bytearray()
    for k in range(n):
        t = k / _WAV_RATE
        speaking = any(s.dub_start <= t < s.dub_end for s in segments)
        if speaking:
            env = 0.35 + 0.3 * abs(math.sin(2 * math.pi * 3.5 * t))  # syllabic envelope
            val = env * math.sin(2 * math.pi * 180 * t)
        else:
            val = 0.02 * math.sin(2 * math.pi * 60 * t)
        frames += struct.pack("<h", int(max(-1.0, min(1.0, val)) * 30000))
    return _wav_container(bytes(frames), _WAV_RATE)


def _wav_container(pcm: bytes, rate: int) -> bytes:
    buf = io.BytesIO()
    data_len = len(pcm)
    buf.write(b"RIFF")
    buf.write(struct.pack("<I", 36 + data_len))
    buf.write(b"WAVE")
    buf.write(b"fmt ")
    buf.write(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
    buf.write(b"data")
    buf.write(struct.pack("<I", data_len))
    buf.write(pcm)
    return buf.getvalue()
