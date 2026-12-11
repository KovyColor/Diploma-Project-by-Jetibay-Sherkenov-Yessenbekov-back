# Architecture description

Owner: Yerassyl Jetibay (Track A) — context and component diagrams, description; Zhanassyl Sherkenov (Track C) — use-case diagram (D-08).
Restored from commit `c81d54d` (22.10.2026) after the template overwrite in `4dfb730`, moved into the template v1.1 structure and revised for R1 comment SR1-11: the three diagrams now exist as Mermaid sources with SVG and PDF exports, the network topology is corrected (the worker is attached to both `app` and `ai`), the queue claim is drawn from the worker, rate limiting moved from Caddy to the API, and a requirement → module → test table is added.

Diagram sources: [`docs/diagrams/src/`](diagrams/src/); exports: [`docs/diagrams/export/`](diagrams/export/) (SVG for the web, PDF for the LaTeX report).

Sources: the architecture follows the supervisor's baseline — student guidance G-01, the template guide G-03, the module table G-05 and the architecture diagram G-06 (Almas Ospanov) — accepted as a starting point by decision D-03. The diagrams and this description are the team's own work; the module list in §3.2 is the G-05 table, shortened. AI assistance is declared in [AI_USAGE.md](../AI_USAGE.md).

## 1. System context

![System context](diagrams/export/07-01-system-context.svg)

Source: [`07-01-system-context.mmd`](diagrams/src/07-01-system-context.mmd) · PDF: [`07-01-system-context.pdf`](diagrams/export/07-01-system-context.pdf)

- **Users** are the four roles of [06 §1](06-requirements.md#1-role-model-the-same-in-01-06-07-and-08): Member, Viewer, Administrator, Auditor. All use a browser over HTTPS inside the organisation's network.
- **Trust boundary** is the organisation's network. The system runs on one server inside it; audio, transcripts and model prompts never cross the boundary (NFR-01, NFR-10).
- **External systems.** At runtime: none. The internet and cloud AI services are explicitly unreachable (tested by SEC-01). During installation only, the `models-init` job downloads model weights from the Hugging Face hub (ADR-002). Exported DOCX/Markdown files leave the system only when a user downloads them; what happens next is outside the system.

## 2. Use cases

![Use cases](diagrams/export/07-02-use-case.svg)

Source: [`07-02-use-case.mmd`](diagrams/src/07-02-use-case.mmd) (replaces `usecase.mermaid` from PR #2; IDs aligned with 06) · PDF: [`07-02-use-case.pdf`](diagrams/export/07-02-use-case.pdf)

Mermaid has no UML use-case notation, so actors are drawn as rounded shapes and use cases as boxes inside the system boundary.

| ID | Use case | Actors | FR IDs | Priority |
|---|---|---|---|---|
| UC-00 | Sign in | all | FR-14 | Must |
| UC-01 | Upload recording with consent | Member | FR-01, FR-02 | Must |
| UC-02 | Record in browser | Member | FR-03, FR-02 | Should |
| UC-03 | Monitor, cancel, retry processing | Member | FR-07, FR-08 | Should |
| UC-04 | Review and edit transcript | Member (edit), Viewer (read) | FR-04 … FR-06, FR-09 | Must |
| UC-05 | Review action items with quote playback | Member | FR-10, FR-11, FR-20 | Must |
| UC-06 | Read summary | Member, Viewer | FR-12, FR-20 | Should |
| UC-07 | Export minutes | Member, Viewer | FR-13, FR-20 | Must |
| UC-08 | Search meetings | Member, Viewer | FR-19 | Should |
| UC-09 | Manage users, roles, workspaces | Administrator | FR-15, FR-16 | Must |
| UC-10 | Set retention / delete meeting | Administrator, Member (own meetings) | FR-17 | Should |
| UC-11 | Inspect audit log | Auditor, Administrator | FR-18 | Should |

## 3. Components (draft)

![Components](diagrams/export/07-03-component.svg)

Source: [`07-03-component.mmd`](diagrams/src/07-03-component.mmd) · PDF: [`07-03-component.pdf`](diagrams/export/07-03-component.pdf)

### 3.1 Containers and networks

The system runs as Docker Compose services on one server. Networks follow [ADR-002](adr/ADR-002-egress-control.md):

| Service | Networks | Responsibility | Interfaces |
|---|---|---|---|
| `caddy` | `edge`, `app` | TLS termination, security headers, request body size cap; the only service that publishes ports (443). Core Caddy has no rate limiter, so rate limiting is done in the API (NFR-08). | HTTPS in; HTTP to `api` |
| `api` | `app` | FastAPI application: authentication and roles (ADR-001), upload, meetings, jobs and SSE, transcripts, action items, export, audit, retention | REST + SSE (`/api/...`, OpenAPI); SQL to `postgres`; file volume |
| `postgres` | `app` | Data, job queue, audit log, sessions | SQL; `LISTEN/NOTIFY` |
| file volume | mounted in `api`, `worker` | Original audio and normalised WAV | file system |
| `worker` | **`app` and `ai`** | AI pipeline: claims jobs, processes audio, writes results | SQL to `postgres` (`app`); file volume; HTTP to `llm` (`ai`) |
| `llm` | `ai` | Local LLM runtime (Ollama / llama.cpp) | HTTP API, JSON-schema constrained output |

`app` and `ai` are `internal: true`, so no service on them has a route to the internet. The worker must reach PostgreSQL and the file volume (on `app`) and the LLM (on `ai`), so it is attached to both (correction from G-06; the 22.10 sketch had it on `ai` only).

### 3.2 Modules

The module split is the supervisor's G-05 table (49 modules), used as the baseline under D-03. Short form:

| Subsystem | Modules | Track |
|---|---|---|
| API (`src/api`) | API-01 core · API-02 auth · API-03 users/admin · API-04 meetings · API-05 media · API-06 jobs · API-07 transcripts · API-08 summaries · API-09 action_items · API-10 search · API-11 export · API-12 audit · API-13 health · API-14 retention_job | A |
| Worker (`src/worker`) | WRK-01 runner · WRK-02 ports · WRK-03 preprocess · WRK-04 vad · WRK-05 asr · WRK-06 diarization (pyannote 4.x, D-07) · WRK-07 alignment · WRK-08 chunking · WRK-09 summarize · WRK-10 extract · WRK-11 validate · WRK-12 adapters (incl. `fakes.py`) · WRK-13 runs · WRK-14 prompts | C |
| Web (`src/web`) | WEB-01 auth · WEB-02 meetings · WEB-03 upload (with consent step) · WEB-04 processing · WEB-05 transcript · WEB-06 summary · WEB-07 actions · WEB-08 search · WEB-09 export · WEB-10 admin · WEB-11 shared · WEB-12 locales · WEB-13 e2e | B |
| Infrastructure and quality | INF-01 compose · INF-02 Caddy · INF-03 CI · INF-04 backup · INF-05 load tests (1 000 **users** per day, NFR-07) · INF-06 security tests · INF-07 evaluation harness · INF-08 usability kit | A/B/C |

### 3.3 End-to-end processing scenario

1. **Upload.** The browser sends the file with the consent confirmation over HTTPS; Caddy forwards to `api`. API-05 checks consent (FR-02), identifies the container with `ffprobe`, computes SHA-256 while streaming to the file volume (FR-01).
2. **Atomic enqueue.** In the same database transaction, the meeting row, the consent record and a `jobs` row with status `queued` are inserted.
3. **Progress subscription.** The browser opens `GET /api/meetings/{id}/events` (SSE); the API `LISTEN`s on the meeting's channel (FR-07).
4. **Claim — by the worker.** The worker runs `SELECT … FOR UPDATE SKIP LOCKED` on `jobs`, sets a lease and moves the job to `running`. Two workers never get the same job; an expired lease returns the job to the queue (NFR-03).
5. **Pipeline.** `preprocess` (16 kHz mono) → `vad` → `asr` (word timestamps, language per segment) → `diarization` → `alignment` → `chunking` → `extract` (LLM, JSON schema) → `validate` (quote must be a substring of the cited segment; relative dates resolved) → `summarize` (*Should*). After each stage the worker updates the job and sends `NOTIFY`.
6. **Completion.** Segments, speakers, action items and the model-run record are written; the final `NOTIFY` updates the UI. Errors store a machine error code and the stage, never a stack trace or content (NFR-03, NFR-09).

### 3.4 Data model

The ER diagram is planned for pre-defense 2 (SR1-11, carried over). Main tables: `workspaces`, `users`, `sessions`, `meetings`, `consents`, `media_files`, `jobs`, `speakers`, `segments`, `words`, `action_items`, `summaries`, `model_runs`, `audit_log`.

## 4. Consistency matrix

| Use case | FR IDs | Components |
|---|---|---|
| UC-00 Sign in | FR-14 | WEB-01, API-02, `postgres` (sessions) |
| UC-01 Upload with consent | FR-01, FR-02 | WEB-03, API-05, API-06, file volume, `postgres` |
| UC-02 Record in browser | FR-03, FR-02 | WEB-03, API-05 |
| UC-03 Monitor, cancel, retry | FR-07, FR-08 | WEB-04, API-06, WRK-01 |
| UC-04 Review and edit transcript | FR-04 … FR-06, FR-09 | WRK-03 … WRK-07, API-07, WEB-05 |
| UC-05 Action items with playback | FR-10, FR-11, FR-20 | WRK-08, WRK-10, WRK-11, `llm`, API-09, WEB-07 |
| UC-06 Read summary | FR-12, FR-20 | WRK-08, WRK-09, `llm`, API-08, WEB-06 |
| UC-07 Export minutes | FR-13, FR-20 | API-11, WEB-09 |
| UC-08 Search | FR-19 | API-10, WEB-08 |
| UC-09 Manage users and roles | FR-15, FR-16 | API-02, API-03, WEB-10 |
| UC-10 Retention / delete | FR-17 | API-14, API-03, WEB-10 |
| UC-11 Audit log | FR-18 | API-12, WEB-10 |

## 5. Traceability: requirement → module → test

Test IDs are defined in [09 §4.2](09-verification-plan.md#42-test-catalogue).

| Requirement | Priority | Modules | Planned tests |
|---|---|---|---|
| FR-01 Upload | Must | API-05, WEB-03, INF-02 | IT-01 |
| FR-02 Consent | Must | API-05, WEB-03, API-12 | IT-02, E2E-01 |
| FR-03 Browser recording | Should | WEB-03 | E2E-04 |
| FR-04 Pre-processing, VAD | Must | WRK-03, WRK-04 | UT-01 |
| FR-05 ASR | Must | WRK-05, WRK-12 | IT-11, EVAL-01 |
| FR-06 Diarization, alignment | Must | WRK-06, WRK-07 | UT-02, EVAL-02 |
| FR-07 Progress | Should | API-06, WRK-01, WEB-04 | IT-03, E2E-01 |
| FR-08 Cancel, retry | Should | API-06, WRK-01 | IT-03 |
| FR-09 Transcript editing | Must | API-07, WEB-05, API-12 | IT-06, E2E-02 |
| FR-10 Action items with evidence | Must | WRK-10, WRK-11, WRK-14 | UT-03, IT-11, EVAL-03 |
| FR-11 Review with playback | Must | API-09, WEB-07 | E2E-03 |
| FR-12 Summary | Should | WRK-08, WRK-09, WRK-14, API-08, WEB-06 | UT-04, EVAL-04 |
| FR-13 Export | Must / Should | API-11, WEB-09 | IT-07, E2E-03 |
| FR-14 Authentication | Must | API-02, WEB-01 | IT-04, SEC-03 |
| FR-15 Role enforcement | Must | API-01, API-02, API-03 | IT-04, E2E-05 |
| FR-16 Workspace isolation | Must | API-04 | IT-05 |
| FR-17 Retention, deletion | Should | API-14, API-03 | IT-08 |
| FR-18 Audit log | Should | API-12, WEB-10 | IT-09 |
| FR-19 Search | Should | API-10, WEB-08 | IT-10 |
| FR-20 AI-output marking | Must | WEB-06, WEB-07, API-11 | IT-07, E2E-03 |
| NFR-01 Zero egress | Must | INF-01, INF-06 | SEC-01 |
| NFR-02 Processing time | Should | WRK-01 … WRK-13, INF-07 | PERF-02 |
| NFR-03 Reliability | Must | WRK-01, API-06 | IT-03 |
| NFR-04 Audit immutability | Must | API-12 | IT-09 |
| NFR-05 i18n | Must | WEB-12 | I18N-01 |
| NFR-06 WCAG 2.2 AA | Should | WEB-11, WEB-13 | A11Y-01 |
| NFR-07 Capacity | Should | API-*, INF-05 | PERF-01 |
| NFR-08 Upload and rate limits | Must | API-05, API-02 | IT-01, SEC-03 |
| NFR-09 Logs without content | Must | API-01, WRK-01 | SEC-02 |
| NFR-10 Data location | Must | INF-01 | SEC-01, inspection |
| NFR-11 Usability | Should | WEB-*, INF-08 | USAB-01 |
| NFR-12 Session security | Must | API-02, INF-02 | SEC-03 |
| NFR-13 AI quality | Should | WRK-05, WRK-06, INF-07 | EVAL-01, EVAL-02 |

## 6. Decisions

- [ADR-001 Authentication and sessions](adr/ADR-001-authentication-and-sessions.md)
- [ADR-002 Egress control and its verification](adr/ADR-002-egress-control.md)
- Technology decisions D-1 … D-6: [05-technology-comparison.md](05-technology-comparison.md)
