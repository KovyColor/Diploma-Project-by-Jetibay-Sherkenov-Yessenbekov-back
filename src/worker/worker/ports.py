"""WRK-02: ports (Clean Architecture). Real adapters such as faster-whisper
or pyannote will implement the same Protocols, so the runner and the tests
do not change when the fake is replaced."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class TranscriptSegment:
    start_ms: int
    end_ms: int
    speaker: str
    text: str
    language: str | None = None


@dataclass(frozen=True)
class Transcription:
    segments: list[TranscriptSegment]
    audio_ms: int
    engine: str
    model: str


@dataclass(frozen=True)
class SpeakerTurn:
    """One turn of a diarization result: who speaks from start_ms to end_ms."""

    start_ms: int
    end_ms: int
    speaker: str


@dataclass(frozen=True)
class Diarization:
    turns: list[SpeakerTurn]
    engine: str
    model: str


class Transcriber(Protocol):
    engine: str
    model: str

    def transcribe(self, audio_path: Path) -> Transcription: ...


class Diarizer(Protocol):
    """WRK-04: speaker diarization. Implemented by the pyannote HTTP adapter
    (adapters/diarization_http.py) and by FakeDiarizer for tests and CI."""

    engine: str
    model: str

    def diarize(self, audio_path: Path, relative_path: str) -> Diarization: ...

    def health(self) -> str:
        """'ok', 'not_configured' or a short machine-readable problem code."""
        ...


class EngineError(Exception):
    """An engine failure with a machine-readable code (no transcript content)."""

    def __init__(self, code: str, transient: bool = False) -> None:
        super().__init__(code)
        self.code = code
        self.transient = transient
