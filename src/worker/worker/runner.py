"""WRK-01: the job loop."""

import logging
import time
from pathlib import Path

import psycopg

from worker import queue
from worker.ports import EngineError, Transcriber

log = logging.getLogger("worker")


def process_one(
    conn: psycopg.Connection, transcriber: Transcriber, media_dir: Path, worker_id: str
) -> bool:
    """Claim and run one job. Returns False when the queue is empty."""
    job = queue.claim(conn, worker_id)
    if job is None:
        return False
    log.info("job %s claimed (meeting %s, attempt %s)", job.id, job.meeting_id, job.attempts)
    started = time.monotonic()
    try:
        result = transcriber.transcribe(media_dir / job.media_path)
    except EngineError as exc:
        retried = queue.fail(conn, job, exc.code, exc.transient)
        log.warning("job %s failed: %s (retry=%s)", job.id, exc.code, retried)
        return True
    except Exception as exc:  # noqa: BLE001 - any engine bug must not break the queue
        # Only the exception class is stored: messages may contain transcript text.
        retried = queue.fail(conn, job, f"internal:{type(exc).__name__}", transient=True)
        log.error("job %s crashed: %s (retry=%s)", job.id, type(exc).__name__, retried)
        return True
    processing_ms = int((time.monotonic() - started) * 1000)
    queue.complete(conn, job, result, processing_ms)
    log.info("job %s done: %s segments", job.id, len(result.segments))
    return True


def run_forever(
    database_url: str,
    transcriber: Transcriber,
    media_dir: Path,
    worker_id: str,
    poll_interval_s: float,
    stale_after_s: int,
) -> None:
    backoff = 1.0
    while True:
        try:
            with psycopg.connect(database_url, autocommit=True) as conn:
                conn.execute(f"LISTEN {queue.JOBS_NEW}")
                backoff = 1.0
                log.info("worker %s ready", worker_id)
                while True:
                    queue.requeue_stale(conn, stale_after_s)
                    while process_one(conn, transcriber, media_dir, worker_id):
                        pass
                    # Sleep until the API announces a new job, or poll on timeout.
                    for _ in conn.notifies(timeout=poll_interval_s, stop_after=1):
                        pass
        except psycopg.OperationalError as exc:
            # NFR-03: survive database restarts with exponential backoff.
            log.warning("database unavailable (%s), retrying in %.0fs", type(exc).__name__, backoff)
            time.sleep(backoff)
            backoff = min(backoff * 2, 60.0)
