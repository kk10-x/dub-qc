"""Dubbing upstreams (real + mock)."""

from .base import Dubber, DubResult
from .elevenlabs import ElevenLabsDubber
from .mock import MockDubber

__all__ = ["DubResult", "Dubber", "ElevenLabsDubber", "MockDubber"]
