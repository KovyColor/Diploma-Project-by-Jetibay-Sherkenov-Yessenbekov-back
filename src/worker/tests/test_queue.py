import json
import threading
from pathlib import Path

import psycopg

from worker import queue
from worker.fakes import FakeTranscriber
from worker.ports import EngineError
from worker.runner import process_one

from .conftest import DATABASE_URL


def test_empty_queue_returns_nothing(db: psycopg.Connection, media_dir: Path) -> None:
    assert queue.claim(db, "w1") is None
    assert process_one(db, FakeTranscriber(), media_dir, "w1") is False


def test_job_is_processed_end_to_end(db, media_dir, enqueue) -> None:
    mid, jid = enqueue(seconds=12)
    assert process_one(db, FakeTranscriber(), media_dir, "w1") is True

    assert db.execute("SELECT status FROM meetings WHERE id=%s", (mid,)).fetchone() == ("done",)
    assert db.execute("SELECT status, attempts FROM jobs WHERE id=%s", (jid,)).fetchone() == (
        "done",
        1,
    )
    segs = db.execute(
        "SELECT idx, start_ms, end_ms FROM transcript_segments WHERE meeting_id=%s ORDER BY idx",
        (mid,),
    ).fetchall()
    assert segs == [(0, 0, 5000), (1, 5000, 10000), (2, 10000, 12000)]
    run = db.execute("SELECT engine, audio_ms FROM model_runs WHERE job_id=%s", (jid,)).fetchone()
    assert run == ("fake", 12000)


def test_status_changes_are_notified(db, media_dir, enqueue) -> None:
    mid, _ = enqueue()
    with psycopg.connect(DATABASE_URL, autocommit=True) as listener:
        listener.execute(f"LISTEN {queue.MEETING_EVENTS}")
        process_one(db, FakeTranscriber(), media_dir, "w1")
        events = [json.loads(n.payload) for n in listener.notifies(timeout=2, stop_after=2)]
    assert [e["meeting_id"] for e in events] == [mid, mid]
    assert events[0]["status"] == "processing" and events[0]["asr_status"] == "running"
    assert events[1]["status"] == "done" and events[1]["asr_status"] == "done"
    # No diarizer configured: the stage says so instead of pretending.
    assert events[1]["diarization_status"] == "not_configured"
    assert events[1]["analysis_status"] == "not_started"


def test_concurrent_workers_never_take_the_same_job(db, enqueue) -> None:
    jobs = {enqueue(seconds=1)[1] for _ in range(30)}
    claimed: list[int] = []
    lock = threading.Lock()

    def worker(name: str) -> None:
        with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
            while (job := queue.claim(conn, name)) is not None:
                with lock:
                    claimed.append(job.id)

    threads = [threading.Thread(target=worker, args=(f"w{i}",)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(claimed) == sorted(jobs)  # every job once, none twice


class _Failing:
    def __init__(self, exc: Exception) -> None:
        self.exc = exc

    def transcribe(self, audio_path: Path):
        raise self.exc


def test_transient_failure_is_retried_later(db, media_dir, enqueue) -> None:
    mid, jid = enqueue()
    process_one(db, _Failing(EngineError("gpu_oom", transient=True)), media_dir, "w1")
    row = db.execute(
        "SELECT status, error_code, run_after > now() FROM jobs WHERE id=%s", (jid,)
    ).fetchone()
    assert row == ("pending", "gpu_oom", True)
    assert db.execute("SELECT status FROM meetings WHERE id=%s", (mid,)).fetchone() == ("queued",)
    assert queue.claim(db, "w1") is None  # backoff: not claimable yet


def test_permanent_failure_stores_only_an_error_code(db, media_dir, enqueue) -> None:
    mid, jid = enqueue()
    secret = "транскрипт с конфиденциальным текстом"
    process_one(db, _Failing(EngineError("bad_audio")), media_dir, "w1")
    assert db.execute("SELECT status, error_code FROM jobs WHERE id=%s", (jid,)).fetchone() == (
        "failed",
        "bad_audio",
    )
    # An unexpected crash keeps only the exception class, never its message.
    mid2, jid2 = enqueue()
    db.execute("UPDATE jobs SET max_attempts = 1 WHERE id=%s", (jid2,))
    process_one(db, _Failing(ValueError(secret)), media_dir, "w1")
    row = db.execute("SELECT status, error_code FROM meetings WHERE id=%s", (mid2,)).fetchone()
    assert row == ("failed", "internal:ValueError")


def test_stale_running_jobs_are_requeued(db, enqueue) -> None:
    mid, jid = enqueue()
    queue.claim(db, "dead-worker")
    db.execute("UPDATE jobs SET locked_at = now() - interval '1 hour' WHERE id=%s", (jid,))
    assert queue.requeue_stale(db, stale_after_s=600) == 1
    job = queue.claim(db, "w2")
    assert job is not None and job.id == jid and job.attempts == 2


def test_permanent_failure_marks_asr_failed_and_skips_later_stages(db, media_dir, enqueue) -> None:
    mid, _ = enqueue()
    process_one(db, _Failing(EngineError("bad_audio")), media_dir, "w1")
    row = db.execute(
        "SELECT asr_status, diarization_status FROM meetings WHERE id=%s", (mid,)
    ).fetchone()
    assert row == ("failed", "skipped")


def test_heartbeat_upserts_worker_row(db) -> None:
    queue.heartbeat(db, "w1", {"asr": {"engine": "fake", "status": "ok"}})
    queue.heartbeat(db, "w1", {"asr": {"engine": "fake", "status": "degraded"}})
    rows = db.execute("SELECT id, engines FROM workers").fetchall()
    assert rows == [("w1", {"asr": {"engine": "fake", "status": "degraded"}})]
