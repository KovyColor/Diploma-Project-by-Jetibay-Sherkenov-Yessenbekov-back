"""Worker settings from environment variables."""

import os
import socket
from dataclasses import dataclass
from pathlib import Path


def _int_or_none(name: str) -> int | None:
    value = os.environ.get(name, "").strip()
    return int(value) if value else None


@dataclass(frozen=True)
class Settings:
    database_url: str
    media_dir: Path
    worker_id: str
    poll_interval_s: float
    stale_after_s: int
    fake_delay_s: float
    # Diarization: "none", "fake" (CI, demo) or "http" (src/diarization service).
    diarizer: str
    diarization_url: str
    diarization_timeout_s: float
    min_speakers: int | None
    max_speakers: int | None
    # Local LLM runtime with an OpenAI-compatible API (Ollama). Empty = off.
    llm_base_url: str
    llm_model: str
    llm_api_key: str
    heartbeat_s: float


def get_settings() -> Settings:
    return Settings(
        database_url=os.environ.get("DATABASE_URL", "postgresql://app:app@localhost:5432/meetings"),
        media_dir=Path(os.environ.get("MEDIA_DIR", "/data/media")),
        worker_id=os.environ.get("WORKER_ID", f"{socket.gethostname()}-{os.getpid()}"),
        poll_interval_s=float(os.environ.get("POLL_INTERVAL_S", "5")),
        stale_after_s=int(os.environ.get("STALE_AFTER_S", "900")),
        fake_delay_s=float(os.environ.get("FAKE_ASR_DELAY_S", "1.0")),
        diarizer=os.environ.get("DIARIZER", "none").strip().lower(),
        diarization_url=os.environ.get("DIARIZATION_URL", "http://diarization:8091"),
        diarization_timeout_s=float(os.environ.get("DIARIZATION_TIMEOUT_S", "900")),
        min_speakers=_int_or_none("DIARIZATION_MIN_SPEAKERS"),
        max_speakers=_int_or_none("DIARIZATION_MAX_SPEAKERS"),
        llm_base_url=os.environ.get("LLM_BASE_URL", "").strip(),
        llm_model=os.environ.get("LLM_MODEL", "").strip(),
        llm_api_key=os.environ.get("LLM_API_KEY", "").strip(),
        heartbeat_s=float(os.environ.get("HEARTBEAT_S", "30")),
    )
