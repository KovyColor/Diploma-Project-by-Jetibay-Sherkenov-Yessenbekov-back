"""WRK-12 (fakes.py): a deterministic fake ASR engine.

It reads the real file (duration from the WAV header, otherwise estimated
from the size), so the whole path upload -> storage -> worker is exercised,
but it needs no GPU, no model weights and no network.
"""

import time
import wave
from pathlib import Path

from worker.ports import Diarization, EngineError, SpeakerTurn, Transcription, TranscriptSegment

_PHRASES = [
    ("ru", "Фиктивный ASR: здесь будет распознанная речь."),
    ("kk", "Жалған ASR: мұнда танылған сөз болады."),
    ("ru", "Обсуждаем задачи на следующую неделю."),
    ("kk", "Келесі аптаға тапсырмаларды талқылаймыз."),
]
_ASSUMED_BITRATE_BPS = 128_000
_MAX_SEGMENTS = 200


def audio_duration_ms(path: Path) -> int:
    try:
        with wave.open(str(path), "rb") as w:
            frames, rate = w.getnframes(), w.getframerate()
            if rate > 0:
                return int(frames * 1000 / rate)
    except (wave.Error, EOFError):
        pass
    return int(path.stat().st_size * 8 * 1000 / _ASSUMED_BITRATE_BPS)


class FakeTranscriber:
    engine = "fake"
    model = "fake-asr-v1"

    def __init__(self, segment_ms: int = 5000, delay_s: float = 0.0) -> None:
        self.segment_ms = segment_ms
        self.delay_s = delay_s

    def transcribe(self, audio_path: Path) -> Transcription:
        if not audio_path.is_file():
            raise EngineError("media_missing")
        duration = max(audio_duration_ms(audio_path), 1)
        step = max(self.segment_ms, -(-duration // _MAX_SEGMENTS))
        segments = []
        for i, start in enumerate(range(0, duration, step)):
            lang, text = _PHRASES[i % len(_PHRASES)]
            segments.append(
                TranscriptSegment(
                    start_ms=start,
                    end_ms=min(start + step, duration),
                    speaker=f"SPEAKER_{i % 2:02d}",
                    text=f"[{i + 1}] {text}",
                    language=lang,
                )
            )
        if self.delay_s:
            time.sleep(self.delay_s)
        return Transcription(segments, duration, self.engine, self.model)


class FakeDiarizer:
    """Deterministic fake of the pyannote service: speakers alternate every
    ``turn_ms`` with a short overlap-free pause, so the alignment code in
    speakers.py is exercised end to end without a GPU or model weights."""

    engine = "fake"
    model = "fake-diarization-v1"

    def __init__(self, turn_ms: int = 7000, speakers: int = 2) -> None:
        self.turn_ms = turn_ms
        self.speakers = speakers

    def diarize(self, audio_path: Path, relative_path: str) -> Diarization:
        if not audio_path.is_file():
            raise EngineError("media_missing")
        duration = max(audio_duration_ms(audio_path), 1)
        turns = [
            SpeakerTurn(
                start, min(start + self.turn_ms, duration), f"SPEAKER_{i % self.speakers:02d}"
            )
            for i, start in enumerate(range(0, duration, self.turn_ms))
        ]
        return Diarization(turns, self.engine, self.model)

    def health(self) -> str:
        return "ok"
