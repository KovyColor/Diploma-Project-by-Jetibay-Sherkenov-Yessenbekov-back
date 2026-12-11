# Technology comparison

Owner: Yerassyl Jetibay (Track A); decision D-3 by Zhanassyl Sherkenov (Track C).
Restored from commit `c81d54d` (22.10.2026) after the template overwrite in `4dfb730`, moved into the template v1.1 structure and revised for R1 comment SR1-09: criteria now carry requirement IDs, unsourced numbers are removed or labelled, decision D-3 is updated per D-07, and the authentication, egress and front-end decisions are added.

Scores: ++ strong, + adequate, − weak, −− unacceptable for the requirement. Weights: 3 = drives a *Must* requirement, 2 = *Should*, 1 = convenience. Version numbers were checked on PyPI / npm on 11.12.2026 and are pinned in the lock files when implementation starts.

## D-1: Application server and API framework

- Requirement drivers: FR-01 (streaming upload with checksum), FR-07 (SSE), FR-14/FR-15 (auth and roles), NFR-03, team skills.
- Alternatives: (1) Python — FastAPI 0.167 + Pydantic v2 + Uvicorn; (2) Go — Gin/Fiber; (3) Node.js — NestJS + Fastify.

| Criterion (requirement ID) | Weight | FastAPI (Python) | Go (Gin/Fiber) | NestJS (Node.js) |
|---|---|---|---|---|
| Shared language and data models with the AI worker (FR-05, FR-06, FR-10) | 3 | ++ same language as the worker; shared Pydantic schemas | − separate models, schema duplicated | − separate models, schema duplicated |
| Typed contract for the web client (FR-09 … FR-13) | 2 | ++ OpenAPI generated from Pydantic models | + via annotations and generators | + via decorators |
| Streaming upload and SSE (FR-01, FR-07) | 3 | + `StreamingResponse`, async request body | ++ native | + native streams |
| Team experience (risk of delay) | 3 | ++ Python used by tracks A and C | − new language for the team | + used by track B only |

- Evidence: FastAPI documentation (https://fastapi.tiangolo.com, accessed 11.12.2026); team skills are self-reported in 10.
- Decision and consequences: **FastAPI.** The web client gets a generated TypeScript client from `/openapi.json`. Raw throughput of Go is not needed for the load in NFR-07 (≈ 5–10 req/s); this is checked by PERF-01.

## D-2: Data storage, search and job queue

- Requirement drivers: NFR-03 (no lost jobs), FR-07 (progress events), FR-19 (fuzzy search), FR-17/FR-18 (retention, audit), NFR-04, single-server deployment (01 §6).
- Alternatives: (1) PostgreSQL only — data, queue with `FOR UPDATE SKIP LOCKED`, events with `LISTEN/NOTIFY`, search with `pg_trgm`; (2) PostgreSQL + Redis (queue) + Elasticsearch (search); (3) SQLite + Celery + RabbitMQ.

| Criterion (requirement ID) | Weight | PostgreSQL only | PostgreSQL + Redis + Elasticsearch | SQLite + RabbitMQ |
|---|---|---|---|---|
| Meeting row and job created atomically; no lost jobs (NFR-03) | 3 | ++ one transaction | − two systems, needs outbox pattern | − SQLite allows one writer at a time |
| Number of services to run and back up on one server (01 §6) | 2 | ++ one | −− three more services | − two |
| Fuzzy search in kk/ru (FR-19) | 2 | + `pg_trgm` trigram similarity | ++ full-text engine | − FTS5 without fuzzy matching |
| Append-only audit enforced in the database (NFR-04) | 3 | ++ trigger | ++ trigger in PostgreSQL | + trigger |
| Progress events (FR-07) | 2 | + `LISTEN/NOTIFY` | ++ Redis pub/sub | + broker |

- Evidence: PostgreSQL documentation on `SELECT … FOR UPDATE SKIP LOCKED`, `LISTEN/NOTIFY` and `pg_trgm` (https://www.postgresql.org/docs/18/, accessed 11.12.2026). PostgreSQL 19 was released on 19.11.2026; we start on 18.x and move to 19 after its first minor release if nothing blocks it.
- Decision and consequences: **PostgreSQL only.** One `pg_dump` covers data, queue and audit. If search quality in kk/ru proves insufficient (IT-10), a dedicated search engine can be added later behind the `search` module.

## D-3: Speech processing and local LLM runtime (updated per D-07)

- Requirement drivers: FR-05 (kk/ru/en ASR with word timestamps), FR-06 (diarization), FR-10 (structured extraction), NFR-01 (offline), NFR-02 and NFR-13 (speed and quality, provisional), RSK-02 (CI without GPU).
- Alternatives: (1) faster-whisper 1.2 (CTranslate2 4.9) + pyannote.audio 4.x with `speaker-diarization-community-1` + Ollama/llama.cpp; (2) OpenAI Whisper (PyTorch) + NVIDIA NeMo diarization + vLLM; (3) whisper.cpp + LocalAI.

| Criterion (requirement ID) | Weight | (1) faster-whisper + pyannote 4.x + Ollama | (2) Whisper (PyTorch) + NeMo + vLLM | (3) whisper.cpp + LocalAI |
|---|---|---|---|---|
| Word timestamps and language per segment (FR-05) | 3 | ++ built in | + built in | + built in |
| Diarization with a maintained model (FR-06, D-07) | 3 | ++ pyannote 4.x `community-1`, also used by WhisperX (LIT-10, LIT-11) | + NeMo models | −− no diarization of its own |
| Structured JSON output from the LLM (FR-10) | 3 | + JSON-schema / grammar-constrained output | ++ guided decoding | + grammars |
| Runs fully offline after installation (NFR-01) | 3 | ++ | ++ | ++ |
| Speed and memory on our hardware (NFR-02) | 3 | **to measure** in the spike (SR1-18) | **to measure** | **to measure** |
| Testable in CI without a GPU (RSK-02) | 2 | ++ adapters behind `Protocol` ports with fakes | + | − C library wrapping |

Speed and memory claims of the 22.10 draft ("up to 4×", "< 12 % DER", "~6–8 GB VRAM") had no source and are removed; they are replaced by our measurements in `eval/spike/README.md` and 09.

**Model candidates and licences** (licences to be confirmed by Zhanassyl from each model card before first use):

| Component | Candidate | Role | Licence (to confirm) |
|---|---|---|---|
| ASR | faster-whisper `small`, `large-v3-turbo` (Whisper weights, LIT-09) | candidates, chosen by EVAL-01 and PERF-02 | MIT (Whisper weights) |
| Diarization | pyannote.audio 4.2 + `speaker-diarization-community-1` | candidate | CC BY 4.0, gated: accept conditions on Hugging Face, token needed once at install |
| LLM | current Qwen and Llama family instruct models that fit the reference VRAM | candidates, chosen by EVAL-03 | per model card (Qwen: mostly Apache 2.0; Llama: custom licence) |
| LLM | `qwen2.5:7b-instruct`, `llama3:8b-instruct` | **baselines only** (D-07) | Apache 2.0 / Llama 3 Community Licence |

- Evidence: PyPI pages of faster-whisper and pyannote.audio (versions checked 11.12.2026); pyannote README on the gated `community-1` model; WhisperX README (https://github.com/m-bain/whisperX, accessed 11.12.2026).
- Decision and consequences: **Alternative (1)**, provisional until the spike confirms it runs within the VRAM of the reference machine. If VRAM is too small, ASR/diarization and the LLM run sequentially with models unloaded between stages (RSK-01).

## D-4: Authentication and sessions

- Requirement drivers: FR-14, FR-15, NFR-08, NFR-12.
- Alternatives: server-side sessions in PostgreSQL with an HttpOnly cookie; JWT access + refresh tokens; external identity provider (Keycloak / LDAP).
- Decision: **server-side sessions**, see [ADR-001](adr/ADR-001-authentication-and-sessions.md).

## D-5: Egress control and its verification

- Requirement drivers: NFR-01, NFR-10.
- Alternatives: Docker `internal: true` networks; host firewall rules (iptables/nftables `DOCKER-USER`); egress proxy with an allow-list.
- Decision: **two internal Docker networks + automated test with a negative control**, host firewall as defence in depth, see [ADR-002](adr/ADR-002-egress-control.md).

## D-6: Front-end framework (to be finalised by pre-defense 2)

- Requirement drivers: FR-09, FR-11 (interactive transcript and player), NFR-05 (i18n), NFR-06 (WCAG 2.2 AA), E2E tests.
- Alternatives: React 19 + TypeScript (current 19.3); Vue 3.5 + TypeScript; Svelte 5 + TypeScript.

| Criterion (requirement ID) | Weight | React 19 + TS | Vue 3 + TS | Svelte 5 + TS |
|---|---|---|---|---|
| Track B experience | 3 | ++ (as planned in 01, 22.10) | + | − |
| Mature i18n library with plural rules for kk/ru (NFR-05) | 2 | ++ | ++ | + |
| Accessible component libraries (NFR-06) | 2 | ++ | + | + |
| Playwright support (E2E) | 2 | ++ | ++ | ++ |

- Decision: **React 19 + TypeScript (proposed)**; Assanali confirms before pre-defense 2.

Sources: the initial stack (FastAPI, PostgreSQL as queue, faster-whisper, pyannote, Ollama) follows supervisor guidance G-01 and the template guide G-03 (Almas Ospanov); D-07 set the model versions. AI assistance is declared in [AI_USAGE.md](../AI_USAGE.md).
