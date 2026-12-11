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
| `api/app/main.py` | API-04, 06, 07, 13 | upload, list, detail, SSE, `/healthz`, `/readyz` |
| `api/app/media.py` | API-05 | magic-byte check, streaming SHA-256, size limit |
| `api/app/migrate.py`, `db/migrations/` | API-01 | plain SQL migrations, applied at API start-up |
| `worker/worker/queue.py` | WRK-01 | claim / complete / fail with backoff / requeue stale jobs |
| `worker/worker/ports.py` | WRK-02 | `Transcriber` protocol: the real faster-whisper adapter will implement it |
| `worker/worker/fakes.py` | WRK-12 | `FakeTranscriber`: no GPU, no model weights, no network |
| `web/` | WEB-03, 04, 05, 12 | upload form with consent, status over SSE, transcript, kk/ru/en |
| `web/Caddyfile` | INF-02 | edge proxy, security headers, SSE without buffering |
| `../compose.yaml` | INF-01 | services and the `edge` / `app` / `ai` networks |
| `../tests/egress/` | INF-06 | zero-egress check with a negative control |
| `../.github/workflows/ci.yml` | INF-03 | lint, unit tests, e2e and egress check on every PR |

## Networks

| Network | `internal` | Attached |
|---|---|---|
| `edge` | no | `web` only (it publishes the port to the browser) |
| `app` | yes | `web`, `api`, `db`, `worker` |
| `ai` | yes | `worker` (later the local LLM runtime) |

The worker is on **both** `app` and `ai`: it needs PostgreSQL and the media volume
(`app`) and will call the LLM runtime (`ai`). Neither network has a gateway to the
internet. `tests/egress/check_egress.sh` proves it from inside each container's
network namespace and includes a negative control: the same probe on the non-internal
`edge` network must detect egress, and CI also starts a deliberately leaky topology
(`tests/egress/compose.leak.yaml`) where the check must fail.

Known limits of the skeleton: no authentication yet (ADR pending), no TLS on the edge
proxy, the ASR is fake, and the `web` proxy itself sits on a non-internal network.

## Run

```bash
cp .env.example .env            # change the password
docker compose up -d --build --wait
open http://127.0.0.1:8080
python3 tests/e2e/smoke.py       # end-to-end check through the proxy
tests/egress/check_egress.sh     # zero-egress check
docker compose down              # add -v to delete the database and recordings
```

## Develop and test without Docker

```bash
docker run -d --name pg -e POSTGRES_USER=app -e POSTGRES_PASSWORD=app \
  -e POSTGRES_DB=meetings -p 5432:5432 postgres:18-alpine
python -m venv .venv && . .venv/bin/activate
pip install -e "src/api[dev]" -e "src/worker[dev]"
(cd src/api && pytest) && (cd src/worker && pytest)   # tests reset the public schema
(cd src/web && npm ci && npm test && npm run build)
```

The tests drop and recreate the `public` schema of `TEST_DATABASE_URL`
(default `postgresql://app:app@localhost:5432/meetings`): never point it at real data.
