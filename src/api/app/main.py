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


class MeetingSummary(BaseModel):
    id: uuid.UUID
    title: str
    status: Status
    error_code: str | None
    media_format: str
    created_at: datetime


class Segment(BaseModel):
    idx: int
    start_ms: int
    end_ms: int
    speaker: str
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
                RETURNING id, title, status, error_code, media_format, created_at
                """,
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
            "SELECT id, title, status, error_code, media_format, created_at"
            " FROM meetings ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
    return [MeetingSummary(**r) for r in rows]


@app.get("/api/meetings/{meeting_id}", response_model=MeetingDetail)
def get_meeting(meeting_id: uuid.UUID) -> MeetingDetail:
    with connect() as conn:
        row = conn.execute(
            "SELECT id, title, status, error_code, media_format, created_at,"
            " original_filename, media_size_bytes, media_sha256"
            " FROM meetings WHERE id = %s",
            (meeting_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "meeting_not_found")
        segs = conn.execute(
            "SELECT idx, start_ms, end_ms, speaker, language, text"
            " FROM transcript_segments WHERE meeting_id = %s ORDER BY idx",
            (meeting_id,),
        ).fetchall()
    return MeetingDetail(**row, segments=[Segment(**s) for s in segs])


def _sse(data: dict) -> str:
    return f"event: status\ndata: {json.dumps(data)}\n\n"


async def _status(conn: psycopg.AsyncConnection, meeting_id: str) -> dict | None:
    cur = await conn.execute("SELECT status, error_code FROM meetings WHERE id = %s", (meeting_id,))
    row = await cur.fetchone()
    if row is None:
        return None
    return {"meeting_id": meeting_id, "status": row[0], "error_code": row[1]}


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
