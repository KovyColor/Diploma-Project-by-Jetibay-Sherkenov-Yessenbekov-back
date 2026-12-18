import io
import os
import wave
from pathlib import Path

import psycopg
import pytest

DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "postgresql://app:app@localhost:5432/meetings")
MIGRATIONS = Path(__file__).resolve().parents[2] / "db" / "migrations"


def make_wav(seconds: float = 12.0, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))
    return buf.getvalue()


@pytest.fixture()
def db() -> psycopg.Connection:
    """A connection to a freshly migrated, empty schema."""
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        for path in sorted(MIGRATIONS.glob("*.sql")):
            conn.execute(path.read_text(encoding="utf-8"))
        yield conn


@pytest.fixture()
def media_dir(tmp_path: Path) -> Path:
    d = tmp_path / "media"
    d.mkdir()
    return d


@pytest.fixture()
def enqueue(db: psycopg.Connection, media_dir: Path):
    def _enqueue(seconds: float = 12.0) -> tuple[str, int]:
        name = f"{os.urandom(6).hex()}.wav"
        data = make_wav(seconds)
        (media_dir / name).write_bytes(data)
        mid = db.execute(
            "WITH w AS (INSERT INTO workspaces (name) VALUES ('w') RETURNING id)"
            " INSERT INTO meetings (workspace_id, title, original_filename, media_path,"
            " media_format, media_size_bytes, media_sha256, consent_confirmed_at)"
            " SELECT w.id, 't', 'a.wav', %s, 'wav', %s, repeat('0', 64), now() FROM w"
            " RETURNING id",
            (name, len(data)),
        ).fetchone()[0]
        jid = db.execute(
            "INSERT INTO jobs (meeting_id) VALUES (%s) RETURNING id", (mid,)
        ).fetchone()[0]
        return str(mid), jid

    return _enqueue
