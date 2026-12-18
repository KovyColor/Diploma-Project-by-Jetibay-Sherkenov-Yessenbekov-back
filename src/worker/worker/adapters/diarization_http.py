"""WRK-04 adapter: the local pyannote diarization service (src/diarization).

Ported from AlemLive's backend/internal/diarization/client.go with two changes
required by our docs: the service sits on the internal ``ai`` network and reads
the recording from the shared read-only media volume, so the audio is not
copied over HTTP, and errors carry codes only.
"""

from pathlib import Path

from worker.adapters.http import redact_url, request_json
from worker.ports import Diarization, EngineError, SpeakerTurn


class HttpDiarizer:
    engine = "pyannote"

    def __init__(
        self,
        base_url: str,
        timeout_s: float = 900,
        min_speakers: int | None = None,
        max_speakers: int | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self.min_speakers = min_speakers
        self.max_speakers = max_speakers
        self.model = "unknown"

    @property
    def endpoint(self) -> str:
        return redact_url(self.base_url)

    def diarize(self, audio_path: Path, relative_path: str) -> Diarization:
        payload: dict = {"path": relative_path}
        if self.min_speakers:
            payload["min_speakers"] = self.min_speakers
        if self.max_speakers:
            payload["max_speakers"] = self.max_speakers
        data = request_json(
            "POST",
            f"{self.base_url}/diarize",
            payload,
            prefix="diarization",
            timeout_s=self.timeout_s,
        )
        try:
            turns = [
                SpeakerTurn(int(t["start_ms"]), int(t["end_ms"]), str(t["speaker"]))
                for t in data["segments"]
            ]
            self.model = str(data.get("model") or self.model)
        except (KeyError, TypeError, ValueError) as exc:
            raise EngineError("diarization_bad_response") from exc
        return Diarization(turns, self.engine, self.model)

    def health(self) -> str:
        try:
            data = request_json(
                "GET", f"{self.base_url}/healthz", prefix="diarization", timeout_s=5
            )
        except EngineError as exc:
            return exc.code
        self.model = str(data.get("model") or self.model)
        return "ok" if data.get("configured") else str(data.get("status") or "not_loaded")
