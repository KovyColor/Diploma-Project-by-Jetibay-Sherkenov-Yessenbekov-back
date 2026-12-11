import io
import os
import wave
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "postgresql://app:app@localhost:5432/meetings")


def make_wav(seconds: float = 3.0, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))
    return buf.getvalue()


@pytest.fixture()
def media_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    d = tmp_path / "media"
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)
    monkeypatch.setenv("MEDIA_DIR", str(d))
    monkeypatch.setenv("MAX_UPLOAD_BYTES", str(1024 * 1024))
    return d


@pytest.fixture()
def db(media_dir: Path):
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        yield conn


@pytest.fixture()
def client(db) -> TestClient:
    from app.main import app

    with TestClient(app) as c:  # runs the lifespan, i.e. the migrations
        yield c
