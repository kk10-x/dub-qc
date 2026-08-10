"""Runtime configuration, loaded from environment / .env."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DUBQC_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Upstream ElevenLabs Dubbing.
    elevenlabs_api_key: str = ""
    elevenlabs_base_url: str = "https://api.elevenlabs.io"
    target_lang: str = "es"  # dub into Spanish by default (longer than EN)
    poll_interval_s: float = 3.0
    poll_timeout_s: float = 600.0

    # When true the app never contacts ElevenLabs — it serves a bundled dub
    # with deliberately planted QC defects plus a real sample transport stream.
    # Lets the whole tool run (and screenshot) with no API key and keeps CI
    # hermetic.
    mock: bool = False

    # Path to the compiled C++ SCTE-35 CLI. Empty -> look up "scte35-qc" on PATH.
    scte35_bin: str = ""

    # QC thresholds.
    drift_tolerance_s: float = 0.30      # max |dub_start - source_start|
    speaking_rate_max_cps: float = 17.0  # characters per second before "rushed"
    overflow_slack_s: float = 0.15       # grace before a dub "overflows" its slot

    # Dev CORS origins for the Vite frontend.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Directory of a built frontend to serve (populated in the container image).
    static_dir: str = "static"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def use_mock(self) -> bool:
        """Mock when explicitly forced or when no API key is configured."""
        return self.mock or not self.elevenlabs_api_key

    @property
    def live_enabled(self) -> bool:
        return bool(self.elevenlabs_api_key) and not self.mock


settings = Settings()
