"""FastAPI application: upload -> PostgreSQL queue -> status/transcript.

Modules from docs/07: API-04 (meetings), API-05 (media), API-06 (jobs,
SSE events), API-07 (transcripts, read only), API-13 (health). Authentication,
roles and the audit log live in app/auth.py, app/users.py, app/audit_api.py.

Every endpoint except /healthz, /readyz and /api/auth/login sits on a router
with the ``authorize`` dependency (FR-14, FR-15), and every meeting query is
filtered by the caller's workspace (FR-16): a meeting of another workspace is
answered with 404, exactly like a meeting that does not exist.
"""

import asyncio
import json
import logging
import os
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal

import psycopg
from fastapi import APIRouter, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from app import audit, audit_api, auth, users
from app.auth import CurrentUser, authorize
from app.config import get_settings
from app.db import connect
from app.media import MediaTooLarge, UnsupportedMedia, store_upload
from app.migrate import migrate

log = logging.getLogger("api")

MEETING_EVENTS = "meeting_events"
JOBS_NEW = "jobs_new"
TERMINAL = {"done", "failed"}

# FR-02: version of the consent text shown next to the checkbox (web i18n
# key "consent"). Bump it when the wording changes; it is stored per meeting.
CONSENT_TEXT_VERSION = "2026-12-v1"

Status = Literal["queued", "processing", "done", "failed"]
StageStatus = Literal[
    "not_started", "pending", "running", "done", "failed", "skipped", "not_configured"
]
SpeakerSource = Literal["asr", "diarization", "manual"]

# Columns shared by the list, the detail view and the SSE payload.
_SUMMARY_COLS = (
    "id, title, status, error_code, media_format, created_at,"
    " asr_status, diarization_status, diarization_error_code, analysis_status"
)


class MeetingSummary(BaseModel):
    id: uuid.UUID
    title: str
    status: Status
    error_code: str | None
    media_format: str
    created_at: datetime
    # Per-stage statuses (idea from AlemLive): a failed optional stage does not
    # hide the transcript, it is reported next to it.
    asr_status: StageStatus
    diarization_status: StageStatus
    diarization_error_code: str | None
    analysis_status: StageStatus


class Segment(BaseModel):
    idx: int
    start_ms: int
    end_ms: int
    speaker: str
    speaker_source: SpeakerSource
    language: str | None
    text: str


class MeetingDetail(MeetingSummary):
    original_filename: str
    media_size_bytes: int
    media_sha256: str
    segments: list[Segment]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    s = get_settings()
    await asyncio.to_thread(migrate, s.database_url, s.migrations_dir)
    admin_login, admin_password = os.environ.get("ADMIN_LOGIN"), os.environ.get("ADMIN_PASSWORD")
    if admin_login and admin_password:
        await asyncio.to_thread(
            auth.bootstrap_admin,
            admin_login,
            admin_password,
            os.environ.get("WORKSPACE_NAME", "Default"),
        )
    yield


app = FastAPI(title="Local AI Meeting Assistant API", version="0.2.0", lifespan=lifespan)

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@app.middleware("http")
async def csrf_guard(request: Request, call_next):
    """ADR-001: SameSite=Strict cookie plus a custom header on every
    state-changing /api request. A cross-site form cannot set the header, and
    a cross-site fetch() with it needs a CORS preflight that the API never
    allows."""
    if (
        request.method not in _SAFE_METHODS
        and request.url.path.startswith("/api/")
        and request.headers.get(auth.CSRF_HEADER) != "1"
    ):
        return JSONResponse({"detail": "csrf_header_missing"}, status_code=403)
    return await call_next(request)


app.include_router(auth.public_router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(audit_api.router)

meetings = APIRouter(prefix="/api", tags=["meetings"], dependencies=[Depends(authorize)])


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict[str, str]:
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as exc:
        raise HTTPException(503, "database unavailable") from exc
    return {"status": "ready"}


@meetings.post("/meetings", status_code=201, response_model=MeetingSummary)
def create_meeting(
    user: CurrentUser,
    title: Annotated[str, Form(min_length=1, max_length=200)],
    consent: Annotated[bool, Form()],
    file: Annotated[UploadFile, File()],
) -> MeetingSummary:
    """Store the file and enqueue a transcription job in one transaction,
    together with the consent record and the audit event."""
    if not consent:
        raise HTTPException(422, "consent_required")
    s = get_settings()
    with connect() as conn:
        recent = conn.execute(
            "SELECT count(*) AS n FROM meetings"
            " WHERE created_by = %s AND created_at > now() - interval '1 hour'",
            (user.id,),
        ).fetchone()["n"]
    if recent >= s.uploads_per_hour:
        raise HTTPException(429, "too_many_uploads", headers={"Retry-After": "3600"})
    try:
        stored = store_upload(file.file, s.media_dir, s.max_upload_bytes)
    except UnsupportedMedia as exc:
        raise HTTPException(415, "unsupported_media_type") from exc
    except MediaTooLarge as exc:
        raise HTTPException(413, "file_too_large") from exc

    try:
        with connect() as conn, conn.transaction():
            row = conn.execute(
                """
                INSERT INTO meetings (workspace_id, created_by, title, original_filename,
                                      media_path, media_format, media_size_bytes,
                                      media_sha256, consent_confirmed_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, now())
                RETURNING """
                + _SUMMARY_COLS,
                (
                    user.workspace_id,
                    user.id,
                    title.strip(),
                    (file.filename or "upload")[:255],
                    stored.relative_path,
                    stored.media_format,
                    stored.size_bytes,
                    stored.sha256,
                ),
            ).fetchone()
            conn.execute(
                "INSERT INTO consents (meeting_id, user_id, text_version) VALUES (%s, %s, %s)",
                (row["id"], user.id, CONSENT_TEXT_VERSION),
            )
            job = conn.execute(
                "INSERT INTO jobs (meeting_id) VALUES (%s) RETURNING id", (row["id"],)
            ).fetchone()
            audit.record(
                conn,
                "meeting_uploaded",
                workspace_id=user.workspace_id,
                actor_id=user.id,
                object_type="meeting",
                object_id=row["id"],
                details={"media_format": stored.media_format, "size_bytes": stored.size_bytes},
            )
            conn.execute("SELECT pg_notify(%s, %s)", (JOBS_NEW, str(job["id"])))
    except BaseException:
        stored.path.unlink(missing_ok=True)
        raise
    log.info("meeting %s queued as job %s", row["id"], job["id"])
    return MeetingSummary(**row)


@meetings.get("/meetings", response_model=list[MeetingSummary])
def list_meetings(user: CurrentUser) -> list[MeetingSummary]:
    with connect() as conn:
        rows = conn.execute(
            f"SELECT {_SUMMARY_COLS} FROM meetings WHERE workspace_id = %s"
            " ORDER BY created_at DESC LIMIT 100",
            (user.workspace_id,),
        ).fetchall()
    return [MeetingSummary(**r) for r in rows]


@meetings.get("/meetings/{meeting_id}", response_model=MeetingDetail)
def get_meeting(meeting_id: uuid.UUID, user: CurrentUser) -> MeetingDetail:
    with connect() as conn:
        row = conn.execute(
            f"SELECT {_SUMMARY_COLS}, original_filename, media_size_bytes, media_sha256"
            " FROM meetings WHERE id = %s AND workspace_id = %s",
            (meeting_id, user.workspace_id),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "meeting_not_found")
        segs = conn.execute(
            "SELECT idx, start_ms, end_ms, speaker, speaker_source, language, text"
            " FROM transcript_segments WHERE meeting_id = %s ORDER BY idx",
            (meeting_id,),
        ).fetchall()
    return MeetingDetail(**row, segments=[Segment(**s) for s in segs])


def _sse(data: dict) -> str:
    return f"event: status\ndata: {json.dumps(data)}\n\n"


# Same shape as the worker's NOTIFY payload (worker/queue.py, _NOTIFY_SQL).
_STATUS_SQL = """
SELECT json_build_object(
    'meeting_id', id::text, 'status', status, 'error_code', error_code,
    'asr_status', asr_status, 'diarization_status', diarization_status,
    'analysis_status', analysis_status)::text
FROM meetings WHERE id = %s
"""


async def _status(conn: psycopg.AsyncConnection, meeting_id: str) -> dict | None:
    cur = await conn.execute(_STATUS_SQL, (meeting_id,))
    row = await cur.fetchone()
    return json.loads(row[0]) if row else None


@meetings.get("/meetings/{meeting_id}/events")
async def meeting_events(meeting_id: uuid.UUID, user: CurrentUser) -> StreamingResponse:
    """Server-Sent Events fed by PostgreSQL LISTEN/NOTIFY."""
    mid = str(meeting_id)
    conn = await psycopg.AsyncConnection.connect(get_settings().database_url, autocommit=True)
    cur = await conn.execute(
        "SELECT 1 FROM meetings WHERE id = %s AND workspace_id = %s", (mid, user.workspace_id)
    )
    if await cur.fetchone() is None:
        await conn.close()
        raise HTTPException(404, "meeting_not_found")
    await conn.execute(f"LISTEN {MEETING_EVENTS}")
    first = await _status(conn, mid)
    if first is None:
        await conn.close()
        raise HTTPException(404, "meeting_not_found")

    async def stream() -> AsyncIterator[str]:
        try:
            last = first
            yield _sse(last)
            while last["status"] not in TERMINAL:
                async for note in conn.notifies(timeout=15):
                    payload = json.loads(note.payload)
                    if payload.get("meeting_id") != mid:
                        continue
                    last = payload
                    yield _sse(last)
                    if last["status"] in TERMINAL:
                        return
                # Timeout: re-read in case a notification was missed, keep proxies alive.
                current = await _status(conn, mid)
                if current and current != last:
                    last = current
                    yield _sse(last)
                else:
                    yield ": keepalive\n\n"
        finally:
            await conn.close()

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


class WorkerInfo(BaseModel):
    id: str
    started_at: datetime
    last_seen_at: datetime
    stale: bool
    engines: dict


class Diagnostics(BaseModel):
    database: dict
    queue: dict[str, int]
    workers: list[WorkerInfo]


@meetings.get("/diagnostics", response_model=Diagnostics)
def diagnostics() -> Diagnostics:
    """Health of the processing chain without secrets (idea from AlemLive's
    /api/diagnostics/recording). The API is not on the ``ai`` network, so the
    state of the AI engines comes from the workers' heartbeats."""
    stale_after = get_settings().worker_stale_after_s
    with connect() as conn:
        migrations = [
            r["name"] for r in conn.execute("SELECT name FROM schema_migrations ORDER BY name")
        ]
        counts = {
            r["status"]: r["n"]
            for r in conn.execute("SELECT status, count(*) AS n FROM jobs GROUP BY status")
        }
        workers = conn.execute(
            "SELECT id, started_at, last_seen_at, engines,"
            " last_seen_at < now() - make_interval(secs => %s) AS stale"
            " FROM workers ORDER BY last_seen_at DESC LIMIT 20",
            (stale_after,),
        ).fetchall()
    return Diagnostics(
        database={"ok": True, "migrations": migrations},
        queue={k: counts.get(k, 0) for k in ("pending", "running", "done", "failed")},
        workers=[WorkerInfo(**w) for w in workers],
    )


app.include_router(meetings)
