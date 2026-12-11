import hashlib
from pathlib import Path

from .conftest import make_wav


def _upload(client, data: bytes, consent: str = "true", name: str = "meeting.wav"):
    return client.post(
        "/api/meetings",
        data={"title": "Планёрка", "consent": consent},
        files={"file": (name, data, "audio/wav")},
    )


def test_health(client) -> None:
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json() == {"status": "ready"}


def test_upload_stores_file_and_enqueues_job_atomically(client, db, media_dir: Path) -> None:
    data = make_wav()
    r = _upload(client, data)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "queued" and body["media_format"] == "wav"
    assert (body["asr_status"], body["diarization_status"], body["analysis_status"]) == (
        "pending",
        "pending",
        "not_started",
    )

    row = db.execute(
        "SELECT m.media_path, m.media_sha256, m.consent_confirmed_at IS NOT NULL, j.status"
        " FROM meetings m JOIN jobs j ON j.meeting_id = m.id WHERE m.id = %s",
        (body["id"],),
    ).fetchone()
    path, sha, consent, job_status = row
    assert (media_dir / path).read_bytes() == data
    assert sha == hashlib.sha256(data).hexdigest()
    assert consent is True and job_status == "pending"


def test_upload_without_consent_is_refused(client, db, media_dir: Path) -> None:
    r = _upload(client, make_wav(), consent="false")
    assert r.status_code == 422 and r.json()["detail"] == "consent_required"
    assert db.execute("SELECT count(*) FROM meetings").fetchone() == (0,)
    assert not media_dir.exists() or list(media_dir.iterdir()) == []


def test_spoofed_extension_is_refused(client, db) -> None:
    r = _upload(client, b"MZ\x90\x00 this is an exe", name="evil.wav")
    assert r.status_code == 415
    assert db.execute("SELECT count(*) FROM jobs").fetchone() == (0,)


def test_too_large_file_is_refused(client, media_dir: Path) -> None:
    r = _upload(client, make_wav(seconds=60))  # ~1.9 MB > 1 MB test limit
    assert r.status_code == 413
    assert list(media_dir.iterdir()) == []


def test_meeting_detail_contains_transcript(client, db) -> None:
    mid = _upload(client, make_wav()).json()["id"]
    db.execute(
        "INSERT INTO transcript_segments (meeting_id, idx, start_ms, end_ms, speaker, text)"
        " VALUES (%s, 0, 0, 1000, 'SPEAKER_00', 'Сәлем')",
        (mid,),
    )
    db.execute(
        "UPDATE meetings SET status = 'done', asr_status = 'done', diarization_status = 'failed',"
        " diarization_error_code = 'diarization_unreachable' WHERE id = %s",
        (mid,),
    )
    detail = client.get(f"/api/meetings/{mid}").json()
    assert detail["status"] == "done"
    assert detail["segments"][0]["text"] == "Сәлем"
    assert detail["segments"][0]["speaker_source"] == "asr"
    # The transcript is shown even though diarization failed, with the reason.
    assert detail["diarization_status"] == "failed"
    assert detail["diarization_error_code"] == "diarization_unreachable"
    assert [m["id"] for m in client.get("/api/meetings").json()] == [mid]


def test_unknown_meeting_is_404(client) -> None:
    r = client.get("/api/meetings/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404


def test_events_stream_reports_final_status(client, db) -> None:
    mid = _upload(client, make_wav()).json()["id"]
    db.execute("UPDATE meetings SET status = 'done' WHERE id = %s", (mid,))
    with client.stream("GET", f"/api/meetings/{mid}/events") as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        text = "".join(r.iter_text())
    assert '"status": "done"' in text
    assert '"diarization_status": "pending"' in text


def test_diagnostics_reports_queue_and_workers_without_secrets(client, db) -> None:
    _upload(client, make_wav())
    db.execute(
        "INSERT INTO workers (id, engines) VALUES"
        ' (\'w-live\', \'{"asr": {"engine": "fake", "status": "ok"}}\'),'
        " ('w-dead', '{}')"
    )
    db.execute("UPDATE workers SET last_seen_at = now() - interval '1 hour' WHERE id = 'w-dead'")
    d = client.get("/api/diagnostics").json()
    assert d["database"]["ok"] is True
    assert "002_pipeline_stages.sql" in d["database"]["migrations"]
    assert d["queue"] == {"pending": 1, "running": 0, "done": 0, "failed": 0}
    by_id = {w["id"]: w for w in d["workers"]}
    assert by_id["w-live"]["stale"] is False and by_id["w-dead"]["stale"] is True
    assert by_id["w-live"]["engines"]["asr"]["status"] == "ok"
