"""WRK-01: the job loop.

Pipeline per job: ASR (must succeed) -> diarization (optional) -> save.
A diarization failure does not fail the meeting: the transcript is saved with
neutral labels and diarization_status = failed (idea taken from AlemLive).
"""

import logging
import time
from dataclasses import replace
from pathlib import Path

import psycopg

from worker import queue
from worker.ports import Diarizer, EngineError, Transcriber, Transcription
from worker.speakers import assign_speakers, normalize_labels

log = logging.getLogger("worker")


def _ms_since(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


def _diarize(
    conn: psycopg.Connection,
    job: queue.Job,
    diarizer: Diarizer | None,
    media_dir: Path,
    transcription: Transcription,
) -> queue.PipelineResult:
    segments = transcription.segments
    sources = ["asr"] * len(segments)
    stage = queue.StageResult("not_configured")
    if diarizer is not None and segments:
        queue.set_stage(conn, job, "diarization", "running")
        started = time.monotonic()
        try:
            d = diarizer.diarize(media_dir / job.media_path, job.media_path)
        except EngineError as exc:
            stage = queue.StageResult("failed", exc.code)
            log.warning("job %s diarization failed: %s", job.id, exc.code)
        except Exception as exc:  # noqa: BLE001 - an optional stage must not break the job
            stage = queue.StageResult("failed", f"internal:{type(exc).__name__}")
            log.error("job %s diarization crashed: %s", job.id, type(exc).__name__)
        else:
            segments, flags = assign_speakers(segments, d.turns)
            sources = ["diarization" if f else "asr" for f in flags]
            stage = queue.StageResult("done", None, d, _ms_since(started))
    elif diarizer is not None:
        stage = queue.StageResult("skipped")
    return queue.PipelineResult(
        transcription=transcription,
        asr_ms=0,
        segments=normalize_labels(segments),
        speaker_sources=sources,
        diarization=stage,
    )


def process_one(
    conn: psycopg.Connection,
    transcriber: Transcriber,
    media_dir: Path,
    worker_id: str,
    diarizer: Diarizer | None = None,
) -> bool:
    """Claim and run one job. Returns False when the queue is empty."""
    job = queue.claim(conn, worker_id)
    if job is None:
        return False
    log.info("job %s claimed (meeting %s, attempt %s)", job.id, job.meeting_id, job.attempts)
    started = time.monotonic()
    try:
        transcription = transcriber.transcribe(media_dir / job.media_path)
    except EngineError as exc:
        retried = queue.fail(conn, job, exc.code, exc.transient)
        log.warning("job %s failed: %s (retry=%s)", job.id, exc.code, retried)
        return True
    except Exception as exc:  # noqa: BLE001 - any engine bug must not break the queue
        # Only the exception class is stored: messages may contain transcript text.
        retried = queue.fail(conn, job, f"internal:{type(exc).__name__}", transient=True)
        log.error("job %s crashed: %s (retry=%s)", job.id, type(exc).__name__, retried)
        return True
    asr_ms = _ms_since(started)
    result = replace(_diarize(conn, job, diarizer, media_dir, transcription), asr_ms=asr_ms)
    queue.complete(conn, job, result)
    log.info(
        "job %s done: %s segments, diarization %s",
        job.id,
        len(result.segments),
        result.diarization.status,
    )
    return True


def engines_report(transcriber: Transcriber, diarizer: Diarizer | None, llm=None) -> dict:
    """What /api/diagnostics shows about this worker. Engine and model names
    and health codes only; endpoints without credentials."""

    def describe(engine) -> dict:
        info = {"engine": engine.engine, "model": engine.model}
        endpoint = getattr(engine, "endpoint", None)
        if endpoint:
            info["endpoint"] = endpoint
        health = getattr(engine, "health", None)
        info["status"] = health() if callable(health) else "ok"
        return info

    report = {"asr": describe(transcriber)}
    report["diarization"] = describe(diarizer) if diarizer else {"status": "not_configured"}
    if llm is not None and getattr(llm, "configured", False):
        report["llm"] = describe(llm)
    else:
        report["llm"] = {"status": "not_configured"}
    return report


def run_forever(
    database_url: str,
    transcriber: Transcriber,
    media_dir: Path,
    worker_id: str,
    poll_interval_s: float,
    stale_after_s: int,
    diarizer: Diarizer | None = None,
    llm=None,
    heartbeat_s: float = 30.0,
) -> None:
    backoff = 1.0
    while True:
        try:
            with psycopg.connect(database_url, autocommit=True) as conn:
                conn.execute(f"LISTEN {queue.JOBS_NEW}")
                backoff = 1.0
                last_beat = 0.0
                log.info("worker %s ready", worker_id)
                while True:
                    if time.monotonic() - last_beat >= heartbeat_s:
                        queue.heartbeat(conn, worker_id, engines_report(transcriber, diarizer, llm))
                        last_beat = time.monotonic()
                    queue.requeue_stale(conn, stale_after_s)
                    while process_one(conn, transcriber, media_dir, worker_id, diarizer):
                        pass
                    # Sleep until the API announces a new job, or poll on timeout.
                    for _ in conn.notifies(timeout=poll_interval_s, stop_after=1):
                        pass
        except psycopg.OperationalError as exc:
            # NFR-03: survive database restarts with exponential backoff.
            log.warning("database unavailable (%s), retrying in %.0fs", type(exc).__name__, backoff)
            time.sleep(backoff)
            backoff = min(backoff * 2, 60.0)
