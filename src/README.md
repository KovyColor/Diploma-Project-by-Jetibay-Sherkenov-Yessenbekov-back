# Walking skeleton

The thinnest end-to-end slice of the system, built before the real AI
components so that pre-defense 2 can run something and show tests:

```
browser ──► web (Caddy + React 19 SPA) ──► api (FastAPI) ──► db (PostgreSQL 18: data + job queue)
                                                                ▲
                                     worker (fake ASR) ─────────┘  FOR UPDATE SKIP LOCKED, LISTEN/NOTIFY
```

1. The user uploads an audio file and confirms participants' consent.
2. The API checks magic bytes (WAV, MP3, M4A, OGG, WebM), streams the file to the
   `media` volume while computing SHA-256, and inserts the meeting **and** the job in
   one transaction, then `NOTIFY jobs_new`.
3. The worker claims the job with `SELECT … FOR UPDATE SKIP LOCKED`, runs the
   **fake** transcriber (deterministic segments from the real file's duration), and
   writes segments + a `model_runs` row in one transaction with `NOTIFY meeting_events`.
4. The browser follows progress over SSE (`/api/meetings/{id}/events`, fed by
   `LISTEN/NOTIFY`) and shows the transcript.

| Path | Module (docs/07) | What is there |
|---|---|---|
| `api/app/main.py` | API-04, 06, 07, 13 | upload, list, detail, SSE, `/healthz`, `/readyz`, `/api/diagnostics` |
| `api/app/media.py` | API-05 | magic-byte check, streaming SHA-256, size limit |
| `api/app/migrate.py`, `db/migrations/` | API-01 | plain SQL migrations, applied at API start-up |
| `worker/worker/queue.py` | WRK-01 | claim / complete / fail with backoff / requeue stale jobs |
| `worker/worker/ports.py` | WRK-02 | `Transcriber` protocol: the real faster-whisper adapter will implement it |
| `worker/worker/fakes.py` | WRK-12 | `FakeTranscriber`, `FakeDiarizer`: no GPU, no model weights, no network |
| `worker/worker/speakers.py` | WRK-05 | diarization turns → transcript segments by overlap, `Speaker N` labels |
| `worker/worker/adapters/diarization_http.py` | WRK-04 | client of the local pyannote service |
| `worker/worker/adapters/llm.py` | WRK-07 | OpenAI-compatible client for the local LLM runtime (Ollama), JSON-schema output; not used by a stage yet |
| `diarization/` | WRK-04 | pyannote.audio 4.x service on the `ai` network (compose profile `ai`) |
| `web/` | WEB-03, 04, 05, 12 | upload form with consent, status over SSE, transcript, kk/ru/en |
| `web/Caddyfile` | INF-02 | edge proxy, security headers, SSE without buffering |
| `../compose.yaml` | INF-01 | services and the `edge` / `app` / `ai` networks |
| `../tests/egress/` | INF-06 | zero-egress check with a negative control |
| `../.github/workflows/ci.yml` | INF-03 | lint, unit tests, e2e and egress check on every PR |

## Borrowed from AlemLive

AlemLive is the team's earlier meeting prototype (Go, LiveKit, Keycloak, cloud
STT/LLM). It is not used as the base because it contradicts docs 01/05/06/07
(Go instead of FastAPI, Keycloak instead of ADR-001 sessions, live video and a
mobile app out of scope, audio sent to an external AI service against NFR-01,
reports in a JSON file instead of PostgreSQL). These ideas were ported:

| Idea | AlemLive source | Here |
|---|---|---|
| Per-stage statuses; a later stage failing keeps earlier results | report `recordingStatus` / `transcriptionStatus` / `analysisStatus` | `meetings.asr_status`, `diarization_status`, `analysis_status` (migration 002); a failed diarization keeps the transcript |
| Diarization by overlap, midpoint fallback, `Speaker N` | `httpapi/diarization.go` | `worker/speakers.py` |
| Never guess names from speaker order | README "Speaker Attribution" | labels stay `Speaker N` until a manual mapping (FR-09); `speaker_source` column |
| pyannote HTTP service | `diarization/app.py` | `diarization/`, updated to pyannote 4.x `community-1`, offline, telemetry off, error codes only |
| OpenAI-compatible LLM client with retries on 429/5xx | `internal/llm/client.go` | `worker/adapters/llm.py`, pointed at a local runtime, key optional |
| Diagnostics endpoint without secrets | `/api/diagnostics/recording` | `/api/diagnostics` (DB, queue, worker heartbeats with engine health) |

## Networks

| Network | `internal` | Attached |
|---|---|---|
| `edge` | no | `web` only (it publishes the port to the browser) |
| `app` | yes | `web`, `api`, `db`, `worker` |
| `ai` | yes | `worker`, `diarization` (profile `ai`), later the local LLM runtime |
| `install` | no | only the one-off `models-init` job (profile `models`), run once at installation (ADR-002) |

The worker is on **both** `app` and `ai`: it needs PostgreSQL and the media volume
(`app`) and will call the LLM runtime (`ai`). Neither network has a gateway to the
internet. `tests/egress/check_egress.sh` proves it from inside each container's
network namespace and includes a negative control: the same probe on the non-internal
`edge` network must detect egress, and CI also starts a deliberately leaky topology
(`tests/egress/compose.leak.yaml`) where the check must fail.

Known limits of the skeleton: no authentication yet (ADR pending), so
`/api/diagnostics` is open too (it becomes Administrator-only with ADR-001); no TLS
on the edge proxy; the ASR is fake; diarization is fake unless the `ai` profile is
used; the `web` proxy itself sits on a non-internal network.

## Run

```bash
cp .env.example .env            # change the password
docker compose up -d --build --wait
open http://127.0.0.1:8080
python3 tests/e2e/smoke.py       # end-to-end check through the proxy
tests/egress/check_egress.sh     # zero-egress check
docker compose down              # add -v to delete the database and recordings

# real diarization (pyannote), see src/diarization/README.md
HF_TOKEN=hf_xxx docker compose --profile models run --rm models-init   # once, online
DIARIZER=http docker compose --profile ai up -d --build --wait         # offline
```

## Develop and test without Docker

```bash
docker run -d --name pg -e POSTGRES_USER=app -e POSTGRES_PASSWORD=app \
  -e POSTGRES_DB=meetings -p 5432:5432 postgres:18-alpine
python -m venv .venv && . .venv/bin/activate
pip install -e "src/api[dev]" -e "src/worker[dev]" -e "src/diarization[dev]"
(cd src/api && pytest) && (cd src/worker && pytest) && (cd src/diarization && pytest)   # tests reset the public schema
(cd src/web && npm ci && npm test && npm run build)
```

The tests drop and recreate the `public` schema of `TEST_DATABASE_URL`
(default `postgresql://app:app@localhost:5432/meetings`): never point it at real data.
