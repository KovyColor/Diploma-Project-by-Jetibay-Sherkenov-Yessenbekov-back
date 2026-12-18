"""Local speaker diarization service (WRK-04, docs/05 D-3).

Ported from AlemLive's diarization/app.py and changed to fit our docs:

* pyannote.audio 4.x with ``pyannote/speaker-diarization-community-1``
  (D-07) instead of 3.1; the *exclusive* output is used, one speaker at a time,
  which is what aligning to transcript segments needs;
* runs offline: weights are downloaded once by the ``models-init`` job
  (ADR-002) and loaded from the local Hugging Face cache, ``HF_HUB_OFFLINE=1``;
* pyannote telemetry is switched off (``PYANNOTE_METRICS_ENABLED=false``),
  otherwise the library tries to send usage metrics out (NFR-01);
* reads the recording from the shared read-only media volume by relative path,
  so audio is not copied over HTTP;
* errors are codes only: AlemLive returned ffmpeg stderr to the caller, which
  can leak file names or content (SR1-10, remark e).
"""

import logging
import os
import subprocess
import tempfile
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

os.environ.setdefault("PYANNOTE_METRICS_ENABLED", "false")

MODEL_NAME = os.environ.get("DIARIZATION_MODEL", "pyannote/speaker-diarization-community-1")
MEDIA_DIR = Path(os.environ.get("MEDIA_DIR", "/data/media"))
NATIVE_FORMATS = {".wav", ".flac"}

log = logging.getLogger("diarization")

# Loader returns a callable: (wav_path, **kwargs) -> list of (start_s, end_s, speaker).
Loader = Callable[[], Callable[..., list[tuple[float, float, str]]]]


def pyannote_loader() -> Callable[..., list[tuple[float, float, str]]]:
    from pyannote.audio import Pipeline  # heavy import, only in the real image

    pipeline = Pipeline.from_pretrained(MODEL_NAME, token=os.environ.get("HF_TOKEN") or None)
    if pipeline is None:
        raise RuntimeError("model_missing")
    try:
        import torch

        if torch.cuda.is_available():
            pipeline.to(torch.device("cuda"))
    except ImportError:
        pass

    def run(wav_path: str, **kwargs: Any) -> list[tuple[float, float, str]]:
        output = pipeline(wav_path, **kwargs)
        annotation = getattr(output, "exclusive_speaker_diarization", None) or getattr(
            output, "speaker_diarization", output
        )
        return [
            (float(turn.start), float(turn.end), str(speaker))
            for turn, _, speaker in annotation.itertracks(yield_label=True)
        ]

    return run


class DiarizeRequest(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    min_speakers: int | None = Field(default=None, ge=1, le=20)
    max_speakers: int | None = Field(default=None, ge=1, le=20)


def resolve_media(relative: str, media_dir: Path) -> Path:
    """Only files inside the media volume may be read."""
    root = media_dir.resolve()
    candidate = (root / relative).resolve()
    if candidate == root or root not in candidate.parents:
        raise HTTPException(400, "bad_path")
    if not candidate.is_file():
        raise HTTPException(404, "media_missing")
    return candidate


def to_wav(path: Path) -> Path:
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    cmd = ["ffmpeg", "-nostdin", "-y", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", out]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        Path(out).unlink(missing_ok=True)
        raise HTTPException(422, "decode_failed") from exc
    return Path(out)


def create_app(loader: Loader = pyannote_loader, media_dir: Path = MEDIA_DIR) -> FastAPI:
    state: dict[str, Any] = {"run": None, "error": None}

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            state["run"] = loader()
        except Exception as exc:  # noqa: BLE001 - keep serving /healthz with the reason
            state["error"] = "model_missing" if "model_missing" in str(exc) else type(exc).__name__
            log.error("diarization model %s not loaded: %s", MODEL_NAME, state["error"])
        yield

    app = FastAPI(title="Local diarization service", lifespan=lifespan)

    @app.get("/healthz")
    def healthz() -> dict:
        ok = state["run"] is not None
        return {
            "status": "ok" if ok else "model_not_loaded",
            "configured": ok,
            "model": MODEL_NAME,
            "error": state["error"],
        }

    @app.post("/diarize")
    def diarize(req: DiarizeRequest) -> dict:
        run = state["run"]
        if run is None:
            raise HTTPException(503, "model_not_loaded")
        source = resolve_media(req.path, media_dir)
        wav = source if source.suffix.lower() in NATIVE_FORMATS else to_wav(source)
        kwargs = {
            k: v
            for k, v in (("min_speakers", req.min_speakers), ("max_speakers", req.max_speakers))
            if v
        }
        try:
            turns = run(str(wav), **kwargs)
        except Exception as exc:  # noqa: BLE001
            log.error("diarization failed: %s", type(exc).__name__)
            raise HTTPException(500, "diarization_failed") from exc
        finally:
            if wav != source:
                wav.unlink(missing_ok=True)
        return {
            "model": MODEL_NAME,
            "segments": [
                {"start_ms": int(s * 1000), "end_ms": int(e * 1000), "speaker": spk}
                for s, e, spk in turns
                if e > s
            ],
        }

    return app


app = create_app()
