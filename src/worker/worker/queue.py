"""PostgreSQL job queue (docs/05 decision 2, docs/07 §2 step 4).

Claiming uses SELECT ... FOR UPDATE SKIP LOCKED, so several workers never
take the same job. State changes and NOTIFY happen in one transaction.
"""

import json
from dataclasses import dataclass

import psycopg

from worker.ports import Transcription

MEETING_EVENTS = "meeting_events"
JOBS_NEW = "jobs_new"


@dataclass(frozen=True)
class Job:
    id: int
    meeting_id: str
    media_path: str
    attempts: int
    max_attempts: int


def _notify(conn: psycopg.Connection, meeting_id: str, status: str, error: str | None) -> None:
    payload = json.dumps({"meeting_id": meeting_id, "status": status, "error_code": error})
    conn.execute("SELECT pg_notify(%s, %s)", (MEETING_EVENTS, payload))


def claim(conn: psycopg.Connection, worker_id: str) -> Job | None:
    with conn.transaction():
        row = conn.execute(
            """
            UPDATE jobs SET status = 'running', attempts = attempts + 1,
                   locked_by = %s, locked_at = now(), updated_at = now()
            WHERE id = (
                SELECT id FROM jobs
                WHERE status = 'pending' AND run_after <= now()
                ORDER BY run_after, id
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            RETURNING id, meeting_id, attempts, max_attempts
            """,
            (worker_id,),
        ).fetchone()
        if row is None:
            return None
        job_id, meeting_id, attempts, max_attempts = row
        media_path = conn.execute(
            "UPDATE meetings SET status = 'processing', error_code = NULL, updated_at = now()"
            " WHERE id = %s RETURNING media_path",
            (meeting_id,),
        ).fetchone()[0]
        _notify(conn, str(meeting_id), "processing", None)
    return Job(job_id, str(meeting_id), media_path, attempts, max_attempts)


def complete(
    conn: psycopg.Connection, job: Job, transcription: Transcription, processing_ms: int
) -> None:
    rtf = round(processing_ms / transcription.audio_ms, 4) if transcription.audio_ms else None
    with conn.transaction():
        conn.execute("DELETE FROM transcript_segments WHERE meeting_id = %s", (job.meeting_id,))
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO transcript_segments"
                " (meeting_id, idx, start_ms, end_ms, speaker, language, text)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s)",
                [
                    (job.meeting_id, i, s.start_ms, s.end_ms, s.speaker, s.language, s.text)
                    for i, s in enumerate(transcription.segments)
                ],
            )
        conn.execute(
            "INSERT INTO model_runs (job_id, stage, engine, model, audio_ms, processing_ms, rtf)"
            " VALUES (%s, 'asr', %s, %s, %s, %s, %s)",
            (
                job.id,
                transcription.engine,
                transcription.model,
                transcription.audio_ms,
                processing_ms,
                rtf,
            ),
        )
        conn.execute(
            "UPDATE jobs SET status = 'done', locked_by = NULL, locked_at = NULL,"
            " error_code = NULL, updated_at = now() WHERE id = %s",
            (job.id,),
        )
        conn.execute(
            "UPDATE meetings SET status = 'done', updated_at = now() WHERE id = %s",
            (job.meeting_id,),
        )
        _notify(conn, job.meeting_id, "done", None)


def fail(conn: psycopg.Connection, job: Job, code: str, transient: bool) -> bool:
    """Record a failure. Returns True if the job was re-queued for a retry."""
    retry = transient and job.attempts < job.max_attempts
    backoff_s = 2**job.attempts * 5
    with conn.transaction():
        if retry:
            conn.execute(
                "UPDATE jobs SET status = 'pending', error_code = %s, locked_by = NULL,"
                " locked_at = NULL, run_after = now() + make_interval(secs => %s),"
                " updated_at = now() WHERE id = %s",
                (code, backoff_s, job.id),
            )
            meeting_status = "queued"
        else:
            conn.execute(
                "UPDATE jobs SET status = 'failed', error_code = %s, locked_by = NULL,"
                " locked_at = NULL, updated_at = now() WHERE id = %s",
                (code, job.id),
            )
            meeting_status = "failed"
        conn.execute(
            "UPDATE meetings SET status = %s, error_code = %s, updated_at = now() WHERE id = %s",
            (meeting_status, code, job.meeting_id),
        )
        _notify(conn, job.meeting_id, meeting_status, code)
    return retry


def requeue_stale(conn: psycopg.Connection, stale_after_s: int) -> int:
    """Return jobs whose worker died mid-run to the queue."""
    with conn.transaction():
        rows = conn.execute(
            "UPDATE jobs SET status = 'pending', locked_by = NULL, locked_at = NULL,"
            " updated_at = now()"
            " WHERE status = 'running' AND locked_at < now() - make_interval(secs => %s)"
            " RETURNING meeting_id",
            (stale_after_s,),
        ).fetchall()
        for (meeting_id,) in rows:
            conn.execute(
                "UPDATE meetings SET status = 'queued', updated_at = now() WHERE id = %s",
                (meeting_id,),
            )
            _notify(conn, str(meeting_id), "queued", None)
    return len(rows)
