# Diarization service

Local speaker diarization for the worker (WRK-04). Ported from the team
prototype AlemLive (`diarization/app.py`) and changed to fit docs 05/07:

| | AlemLive | Here |
|---|---|---|
| Model | pyannote 3.1 (`speaker-diarization-3.1`) | pyannote.audio 4.2 + `speaker-diarization-community-1` (D-07), exclusive output |
| Network | public port 8091, internet for the model | internal `ai` network only, no published port |
| Weights | downloaded at start with `HF_TOKEN` | downloaded once by `models-init` (ADR-002), then `HF_HUB_OFFLINE=1` |
| Telemetry | pyannote default | `PYANNOTE_METRICS_ENABLED=false` (NFR-01) |
| Input | audio uploaded over HTTP | relative path in the read-only media volume |
| Errors | ffmpeg stderr returned to the caller | codes only (`bad_path`, `media_missing`, `decode_failed`, `model_not_loaded`, `diarization_failed`) |

## API

- `GET /healthz` → `{"status", "configured", "model", "error"}`
- `POST /diarize` with `{"path": "ab/cd.wav", "min_speakers"?, "max_speakers"?}` →
  `{"model", "segments": [{"start_ms", "end_ms", "speaker"}]}`

## Run with the stack

```bash
# once, with internet: accept the model conditions on Hugging Face first
HF_TOKEN=hf_xxx docker compose --profile models run --rm models-init
# then, offline
DIARIZER=http docker compose --profile ai up -d --build --wait
```

Without the `ai` profile the worker uses `DIARIZER=fake` (CI and demos) or
`DIARIZER=none`.

## Tests

The tests use a fake pipeline, so they need neither torch nor the model:

```bash
pip install -e "src/diarization[dev]" && (cd src/diarization && pytest)
```
