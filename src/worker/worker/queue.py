"""PostgreSQL job queue (docs/05 decision 2, docs/07 §2 step 4).

Claiming uses SELECT ... FOR UPDATE SKIP LOCKED, so several workers never
take the same job. State changes and NOTIFY happen in one transaction.
"""

from dataclasses import dataclass, field

import psycopg
from psycopg.types.json import Jsonb

from worker.ports import Diarization, Transcription, TranscriptSegment

MEETING_EVENTS = "meeting_events"
JOBS_NEW = "jobs_new"


@dataclass(frozen=True)
class Job:
    id: int
    meeting_id: str
    media_path: str
    attempts: int
    max_attempts: int


@dataclass(frozen=True)
class StageResult:
    """Outcome of an optional stage (diarization now, analysis later)."""

    status: str  # done | failed | not_configured | skipped
    error_code: str | None = None
    result: Diarization | None = None
    processing_ms: int = 0


@dataclass(frozen=True)
class PipelineResult:
    transcription: Transcription
    asr_ms: int
    segments: list[TranscriptSegment]
    speaker_sources: list[str]
    diarization: StageResult = field(default_factory=lambda: StageResult("not_configured"))


# The SSE payload carries the overall status and every stage status, read from
# the row itself so the API and the worker can never disagree on its shape.
_NOTIFY_SQL = """
SELECT pg_notify(%s, json_build_object(
    'meeting_id', id::text, 'status', status, 'error_code', error_code,
    'asr_status', asr_status, 'diarization_status', diarization_status,
    'analysis_status', analysis_status)::text)
FROM meetings WHERE id = %s
"""


def _notify(conn: psycopg.Connection, meeting_id: str) -> None:
    conn.execute(_NOTIFY_SQL, (MEETING_EVENTS, meeting_id))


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
            "UPDATE meetings SET status = 'processing', error_code = NULL,"
            " asr_status = 'running', diarization_status = 'pending',"
            " diarization_error_code = NULL, updated_at = now()"
            " WHERE id = %s RETURNING media_path",
            (meeting_id,),
        ).fetchone()[0]
        _notify(conn, str(meeting_id))
    return Job(job_id, str(meeting_id), media_path, attempts, max_attempts)


def set_stage(conn: psycopg.Connection, job: Job, stage: str, status: str) -> None:
    """Mark a stage as running so the browser sees progress between stages."""
    column = {"asr": "asr_status", "diarization": "diarization_status"}[stage]
    with conn.transaction():
        conn.execute(
            f"UPDATE meetings SET {column} = %s, updated_at = now() WHERE id = %s",
            (status, job.meeting_id),
        )
        _notify(conn, job.meeting_id)


def _model_run(
    conn: psycopg.Connection,
    job: Job,
    stage: str,
    engine: str,
    model: str,
    audio_ms: int,
    processing_ms: int,
) -> None:
    rtf = round(processing_ms / audio_ms, 4) if audio_ms else None
    conn.execute(
        "INSERT INTO model_runs (job_id, stage, engine, model, audio_ms, processing_ms, rtf)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (job.id, stage, engine, model, audio_ms, processing_ms, rtf),
    )


def complete(conn: psycopg.Connection, job: Job, result: PipelineResult) -> None:
    t = result.transcription
    d = result.diarization
    with conn.transaction():
        conn.execute("DELETE FROM transcript_segments WHERE meeting_id = %s", (job.meeting_id,))
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO transcript_segments"
                " (meeting_id, idx, start_ms, end_ms, speaker, speaker_source, language, text)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                [
                    (job.meeting_id, i, s.start_ms, s.end_ms, s.speaker, src, s.language, s.text)
                    for i, (s, src) in enumerate(
                        zip(result.segments, result.speaker_sources, strict=True)
                    )
                ],
            )
        _model_run(conn, job, "asr", t.engine, t.model, t.audio_ms, result.asr_ms)
        if d.result is not None:
            _model_run(
                conn,
                job,
                "diarization",
                d.result.engine,
                d.result.model,
                t.audio_ms,
                d.processing_ms,
            )
        conn.execute(
            "UPDATE jobs SET status = 'done', locked_by = NULL, locked_at = NULL,"
            " error_code = NULL, updated_at = now() WHERE id = %s",
            (job.id,),
        )
        # The meeting is done even if diarization failed: the transcript is kept
        # with neutral labels and the stage status says what happened.
        conn.execute(
            "UPDATE meetings SET status = 'done', asr_status = 'done',"
            " diarization_status = %s, diarization_error_code = %s, updated_at = now()"
            " WHERE id = %s",
            (d.status, d.error_code, job.meeting_id),
        )
        _notify(conn, job.meeting_id)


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
            meeting_status, asr_status = "queued", "pending"
        else:
            conn.execute(
                "UPDATE jobs SET status = 'failed', error_code = %s, locked_by = NULL,"
                " locked_at = NULL, updated_at = now() WHERE id = %s",
                (code, job.id),
            )
            meeting_status, asr_status = "failed", "failed"
        conn.execute(
            "UPDATE meetings SET status = %s, error_code = %s, asr_status = %s,"
            " diarization_status = CASE WHEN %s = 'failed' THEN 'skipped'"
            " ELSE 'pending' END, updated_at = now() WHERE id = %s",
            (meeting_status, code, asr_status, asr_status, job.meeting_id),
        )
        _notify(conn, job.meeting_id)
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
                "UPDATE meetings SET status = 'queued', asr_status = 'pending',"
                " diarization_status = 'pending', updated_at = now() WHERE id = %s",
                (meeting_id,),
            )
            _notify(conn, str(meeting_id))
    return len(rows)


def heartbeat(conn: psycopg.Connection, worker_id: str, engines: dict) -> None:
    """Upsert this worker's heartbeat for /api/diagnostics (no secrets)."""
    conn.execute(
        "INSERT INTO workers (id, engines) VALUES (%s, %s)"
        " ON CONFLICT (id) DO UPDATE SET last_seen_at = now(), engines = EXCLUDED.engines",
        (worker_id, Jsonb(engines)),
    )
