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
        statuses = [n.payload for n in listener.notifies(timeout=2, stop_after=2)]
    assert [f'"meeting_id": "{mid}"' in p for p in statuses] == [True, True]
    assert '"processing"' in statuses[0] and '"done"' in statuses[1]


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
