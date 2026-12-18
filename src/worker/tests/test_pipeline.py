"""Diarization stage in the job loop (fake engines, real PostgreSQL)."""

from pathlib import Path

from worker.fakes import FakeDiarizer, FakeTranscriber
from worker.ports import EngineError
from worker.runner import engines_report, process_one


def _meeting(db, mid):
    return db.execute(
        "SELECT status, asr_status, diarization_status, diarization_error_code"
        " FROM meetings WHERE id=%s",
        (mid,),
    ).fetchone()


def _segments(db, mid):
    return db.execute(
        "SELECT start_ms, speaker, speaker_source FROM transcript_segments"
        " WHERE meeting_id=%s ORDER BY idx",
        (mid,),
    ).fetchall()


def test_diarization_relabels_segments(db, media_dir, enqueue) -> None:
    mid, jid = enqueue(seconds=21)
    # ASR segments every 5 s; fake speakers change every 7 s.
    process_one(db, FakeTranscriber(), media_dir, "w1", FakeDiarizer(turn_ms=7000))
    assert _meeting(db, mid) == ("done", "done", "done", None)
    assert _segments(db, mid) == [
        (0, "Speaker 1", "diarization"),  # 0-5 s: all in turn 0
        (5000, "Speaker 2", "diarization"),  # 5-10 s: 2 s turn 0, 3 s turn 1
        (10000, "Speaker 2", "diarization"),  # 10-15 s: 4 s turn 1
        (15000, "Speaker 1", "diarization"),  # 15-20 s: 5 s turn 2
        (20000, "Speaker 1", "diarization"),
    ]
    stages = db.execute(
        "SELECT stage, engine FROM model_runs WHERE job_id=%s ORDER BY id", (jid,)
    ).fetchall()
    assert stages == [("asr", "fake"), ("diarization", "fake")]


class _BrokenDiarizer:
    engine, model = "pyannote", "x"

    def __init__(self, exc: Exception) -> None:
        self.exc = exc

    def diarize(self, audio_path: Path, relative_path: str):
        raise self.exc

    def health(self) -> str:
        return "diarization_unreachable"


def test_diarization_failure_keeps_the_transcript(db, media_dir, enqueue) -> None:
    mid, _ = enqueue(seconds=12)
    diarizer = _BrokenDiarizer(EngineError("diarization_unreachable", transient=True))
    process_one(db, FakeTranscriber(), media_dir, "w1", diarizer)
    assert _meeting(db, mid) == ("done", "done", "failed", "diarization_unreachable")
    segs = _segments(db, mid)
    assert len(segs) == 3 and {s[2] for s in segs} == {"asr"}
    assert {s[1] for s in segs} == {"Speaker 1", "Speaker 2"}  # neutral, normalised


def test_diarization_crash_stores_only_the_class(db, media_dir, enqueue) -> None:
    mid, _ = enqueue()
    process_one(db, FakeTranscriber(), media_dir, "w1", _BrokenDiarizer(RuntimeError("секрет")))
    assert _meeting(db, mid)[2:] == ("failed", "internal:RuntimeError")


def test_engines_report_has_no_secrets() -> None:
    class _LLM:
        engine, model, configured, endpoint = "openai-compatible", "qwen", True, "http://llm:11434"

        def health(self) -> str:
            return "ok"

    report = engines_report(FakeTranscriber(), None, _LLM())
    assert report == {
        "asr": {"engine": "fake", "model": "fake-asr-v1", "status": "ok"},
        "diarization": {"status": "not_configured"},
        "llm": {
            "engine": "openai-compatible",
            "model": "qwen",
            "endpoint": "http://llm:11434",
            "status": "ok",
        },
    }
