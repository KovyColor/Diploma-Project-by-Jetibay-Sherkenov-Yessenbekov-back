"""API-01: settings from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str
    media_dir: Path
    max_upload_bytes: int
    migrations_dir: Path
    worker_stale_after_s: int


def get_settings() -> Settings:
    return Settings(
        database_url=os.environ.get("DATABASE_URL", "postgresql://app:app@localhost:5432/meetings"),
        media_dir=Path(os.environ.get("MEDIA_DIR", "/data/media")),
        max_upload_bytes=int(os.environ.get("MAX_UPLOAD_BYTES", str(500 * 1024 * 1024))),
        migrations_dir=Path(
            os.environ.get(
                "MIGRATIONS_DIR",
                str(Path(__file__).resolve().parents[2] / "db" / "migrations"),
            )
        ),
        # A worker whose heartbeat is older than this is shown as stale.
        worker_stale_after_s=int(os.environ.get("WORKER_STALE_AFTER_S", "120")),
    )
