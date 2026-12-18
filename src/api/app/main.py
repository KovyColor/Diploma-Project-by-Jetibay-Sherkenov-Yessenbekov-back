"""FastAPI application: upload -> PostgreSQL queue -> status/transcript.

Modules from docs/07: API-04 (meetings), API-05 (media), API-06 (jobs,
SSE events), API-07 (transcripts, read only), API-13 (health).
"""

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal

import psycopg
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.config import get_settings
from app.db import connect
from app.media import MediaTooLarge, UnsupportedMedia, store_upload
from app.migrate import migrate

log = logging.getLogger("api")

MEETING_EVENTS = "meeting_events"
JOBS_NEW = "jobs_new"
TERMINAL = {"done", "failed"}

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
    yield


app = FastAPI(title="Local AI Meeting Assistant API", version="0.1.0", lifespan=lifespan)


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


@app.post("/api/meetings", status_code=201, response_model=MeetingSummary)
def create_meeting(
    title: Annotated[str, Form(min_length=1, max_length=200)],
    consent: Annotated[bool, Form()],
    file: Annotated[UploadFile, File()],
) -> MeetingSummary:
    """Store the file and enqueue a transcription job in one transaction."""
    if not consent:
        raise HTTPException(422, "consent_required")
    s = get_settings()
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
                INSERT INTO meetings (title, original_filename, media_path, media_format,
                                      media_size_bytes, media_sha256, consent_confirmed_at)
                VALUES (%s, %s, %s, %s, %s, %s, now())
                RETURNING """
                + _SUMMARY_COLS,
                (
                    title.strip(),
                    (file.filename or "upload")[:255],
                    stored.relative_path,
                    stored.media_format,
                    stored.size_bytes,
                    stored.sha256,
                ),
            ).fetchone()
            job = conn.execute(
                "INSERT INTO jobs (meeting_id) VALUES (%s) RETURNING id", (row["id"],)
            ).fetchone()
            conn.execute("SELECT pg_notify(%s, %s)", (JOBS_NEW, str(job["id"])))
    except BaseException:
        stored.path.unlink(missing_ok=True)
        raise
    log.info("meeting %s queued as job %s", row["id"], job["id"])
    return MeetingSummary(**row)


@app.get("/api/meetings", response_model=list[MeetingSummary])
def list_meetings() -> list[MeetingSummary]:
    with connect() as conn:
        rows = conn.execute(
            f"SELECT {_SUMMARY_COLS} FROM meetings ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
    return [MeetingSummary(**r) for r in rows]


@app.get("/api/meetings/{meeting_id}", response_model=MeetingDetail)
def get_meeting(meeting_id: uuid.UUID) -> MeetingDetail:
    with connect() as conn:
        row = conn.execute(
            f"SELECT {_SUMMARY_COLS}, original_filename, media_size_bytes, media_sha256"
            " FROM meetings WHERE id = %s",
            (meeting_id,),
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


@app.get("/api/meetings/{meeting_id}/events")
async def meeting_events(meeting_id: uuid.UUID) -> StreamingResponse:
    """Server-Sent Events fed by PostgreSQL LISTEN/NOTIFY."""
    mid = str(meeting_id)
    conn = await psycopg.AsyncConnection.connect(get_settings().database_url, autocommit=True)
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


@app.get("/api/diagnostics", response_model=Diagnostics)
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
