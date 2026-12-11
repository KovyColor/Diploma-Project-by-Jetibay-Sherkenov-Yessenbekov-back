from pathlib import Path

import pytest

from worker.fakes import FakeTranscriber, audio_duration_ms
from worker.ports import EngineError

from .conftest import make_wav


def test_duration_is_read_from_wav_header(tmp_path: Path) -> None:
    p = tmp_path / "a.wav"
    p.write_bytes(make_wav(seconds=7.5))
    assert audio_duration_ms(p) == 7500


def test_segments_cover_the_whole_recording(tmp_path: Path) -> None:
    p = tmp_path / "a.wav"
    p.write_bytes(make_wav(seconds=12))
    result = FakeTranscriber(segment_ms=5000).transcribe(p)
    assert [(s.start_ms, s.end_ms) for s in result.segments] == [
        (0, 5000),
        (5000, 10000),
        (10000, 12000),
    ]
    assert {s.speaker for s in result.segments} == {"SPEAKER_00", "SPEAKER_01"}
    assert result.audio_ms == 12000 and result.engine == "fake"


def test_output_is_deterministic(tmp_path: Path) -> None:
    p = tmp_path / "a.wav"
    p.write_bytes(make_wav(seconds=30))
    assert FakeTranscriber().transcribe(p) == FakeTranscriber().transcribe(p)


def test_long_recordings_are_capped_at_200_segments(tmp_path: Path) -> None:
    p = tmp_path / "a.wav"
    p.write_bytes(make_wav(seconds=3 * 3600, rate=8000))
    assert len(FakeTranscriber().transcribe(p).segments) <= 200


def test_missing_file_is_an_engine_error(tmp_path: Path) -> None:
    with pytest.raises(EngineError) as err:
        FakeTranscriber().transcribe(tmp_path / "nope.wav")
    assert err.value.code == "media_missing"
