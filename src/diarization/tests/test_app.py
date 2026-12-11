from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from diarization.app import create_app


def fake_loader():
    calls = []

    def run(wav_path: str, **kwargs):
        calls.append((wav_path, kwargs))
        return [(0.0, 1.5, "SPEAKER_00"), (1.5, 1.5, "SPEAKER_01"), (1.5, 4.0, "SPEAKER_01")]

    run.calls = calls
    return run


@pytest.fixture()
def media(tmp_path: Path) -> Path:
    d = tmp_path / "media"
    (d / "ab").mkdir(parents=True)
    (d / "ab" / "x.wav").write_bytes(b"RIFF....WAVE")
    (tmp_path / "secret.wav").write_bytes(b"RIFF")
    return d


def test_diarize_returns_turns_in_ms(media: Path) -> None:
    with TestClient(create_app(fake_loader, media)) as c:
        assert c.get("/healthz").json()["configured"] is True
        r = c.post("/diarize", json={"path": "ab/x.wav", "max_speakers": 3})
    assert r.status_code == 200
    assert r.json()["segments"] == [  # the empty turn is dropped
        {"start_ms": 0, "end_ms": 1500, "speaker": "SPEAKER_00"},
        {"start_ms": 1500, "end_ms": 4000, "speaker": "SPEAKER_01"},
    ]


@pytest.mark.parametrize("path", ["../secret.wav", "/etc/passwd", "ab/../../secret.wav", "."])
def test_paths_outside_media_are_refused(media: Path, path: str) -> None:
    with TestClient(create_app(fake_loader, media)) as c:
        r = c.post("/diarize", json={"path": path})
    assert r.status_code == 400 and r.json()["detail"] == "bad_path"


def test_missing_file(media: Path) -> None:
    with TestClient(create_app(fake_loader, media)) as c:
        r = c.post("/diarize", json={"path": "ab/none.wav"})
    assert r.status_code == 404 and r.json()["detail"] == "media_missing"


def test_model_not_loaded_is_reported_not_crashed(media: Path) -> None:
    def broken():
        raise RuntimeError("model_missing")

    with TestClient(create_app(broken, media)) as c:
        h = c.get("/healthz").json()
        r = c.post("/diarize", json={"path": "ab/x.wav"})
    assert h["configured"] is False and h["error"] == "model_missing"
    assert r.status_code == 503 and r.json()["detail"] == "model_not_loaded"


def test_engine_errors_do_not_leak_messages(media: Path) -> None:
    def loader():
        def run(wav_path, **kw):
            raise ValueError("Секретный фрагмент транскрипта")

        return run

    with TestClient(create_app(loader, media)) as c:
        r = c.post("/diarize", json={"path": "ab/x.wav"})
    assert r.status_code == 500 and r.json() == {"detail": "diarization_failed"}
