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


class Transcriber(Protocol):
    def transcribe(self, audio_path: Path) -> Transcription: ...


class EngineError(Exception):
    """An engine failure with a machine-readable code (no transcript content)."""

    def __init__(self, code: str, transient: bool = False) -> None:
        super().__init__(code)
        self.code = code
        self.transient = transient
