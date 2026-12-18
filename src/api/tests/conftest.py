import io
import os
import uuid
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


PASSWORD = "correct horse battery staple"
# The session cookie is Secure, so the test client talks "https"; every
# state-changing request carries the CSRF header like the web client does.
CLIENT_KW = {"base_url": "https://testserver", "headers": {"X-CSRF-Protection": "1"}}


@pytest.fixture()
def client(db) -> TestClient:
    """An anonymous client. Entering it runs the lifespan, i.e. the migrations."""
    from app.main import app

    with TestClient(app, **CLIENT_KW) as c:
        yield c


def insert_workspace(db, name: str = "Workspace A") -> uuid.UUID:
    return db.execute("INSERT INTO workspaces (name) VALUES (%s) RETURNING id", (name,)).fetchone()[
        0
    ]


@pytest.fixture()
def workspace(client, db) -> uuid.UUID:
    return insert_workspace(db)


@pytest.fixture()
def make_user(db, workspace):
    from app.auth import hash_password

    hashed = hash_password(PASSWORD)  # hashed once: Argon2id is slow on purpose
    counter = iter(range(1000))

    def _make(role: str, ws: uuid.UUID | None = None, login: str | None = None) -> dict:
        login = login or f"{role}{next(counter)}"
        uid = db.execute(
            "INSERT INTO users (workspace_id, login, display_name, password_hash, role)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (ws or workspace, login, login.title(), hashed, role),
        ).fetchone()[0]
        return {"id": uid, "login": login, "workspace_id": ws or workspace}

    return _make


@pytest.fixture()
def as_role(client, make_user):
    """as_role("viewer") -> a client signed in as a new viewer."""
    from app.main import app

    def _as(role: str, ws: uuid.UUID | None = None) -> TestClient:
        u = make_user(role, ws)
        c = TestClient(app, **CLIENT_KW)
        r = c.post("/api/auth/login", json={"login": u["login"], "password": PASSWORD})
        assert r.status_code == 200, r.text
        c.user = u
        return c

    return _as


@pytest.fixture()
def member(as_role) -> TestClient:
    return as_role("member")


@pytest.fixture()
def admin(as_role) -> TestClient:
    return as_role("administrator")
