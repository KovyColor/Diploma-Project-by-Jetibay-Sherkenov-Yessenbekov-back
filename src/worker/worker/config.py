"""Worker settings from environment variables."""

import os
import socket
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str
    media_dir: Path
    worker_id: str
    poll_interval_s: float
    stale_after_s: int
    fake_delay_s: float


def get_settings() -> Settings:
    return Settings(
        database_url=os.environ.get("DATABASE_URL", "postgresql://app:app@localhost:5432/meetings"),
        media_dir=Path(os.environ.get("MEDIA_DIR", "/data/media")),
        worker_id=os.environ.get("WORKER_ID", f"{socket.gethostname()}-{os.getpid()}"),
        poll_interval_s=float(os.environ.get("POLL_INTERVAL_S", "5")),
        stale_after_s=int(os.environ.get("STALE_AFTER_S", "900")),
        fake_delay_s=float(os.environ.get("FAKE_ASR_DELAY_S", "1.0")),
    )
