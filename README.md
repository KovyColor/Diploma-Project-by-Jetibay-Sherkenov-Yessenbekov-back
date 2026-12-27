# Local AI Meeting Assistant

A system that runs on an organisation's own server and turns a meeting recording in Kazakh, Russian or English into a transcript with speakers, a summary and a list of action items, each backed by a quote from the recording. No meeting data leaves the server. It is meant for organisations that cannot send recordings to cloud meeting assistants.

> **Project stage, 27 December 2026:** a walking skeleton. Sign-in, roles, upload, the job queue and the web interface work. Speech recognition is still a stub that returns ready-made phrases. See [Current status](#current-status).

Group diploma project, Astana IT University, School of Software Engineering, 2026–2027.

**Topic:** Development of a Local AI-Based System for Automated Transcription, Summarization, and Action-Item Extraction from Corporate Meetings

**Official Russian topic:** Разработка локальной системы на основе искусственного интеллекта для автоматической транскрибации, суммаризации корпоративных совещаний и выделения поручений

**Official Kazakh topic:** Кеңестерді транскрипциялау мен тапсырмаларды автоматтандыруға арналған жергілікті ЖИ жүйесін әзірлеу

## Problem statement

Minutes and assignments are usually written by hand after a meeting, which takes time and lets details slip. Cloud assistants such as Otter.ai or Fireflies.ai automate this, but they process the recording on the vendor's servers. A recording of employees' voices is personal data under the Law of the Republic of Kazakhstan No. 94-V, and many organisations also treat the content as confidential. Kazakh speech is harder still: recognition errors specific to the language are documented in the literature (LIT-03 in the [literature review](docs/03-literature-review.md)).

The team has not interviewed users yet, so the need described here is a hypothesis. At least three interviews are planned before pre-defense 2 ([interview plan](docs/02-relevance/README.md)).

## Target users

| Role in the system | Who it is | What they do |
|---|---|---|
| Member | Meeting organiser or secretary | Uploads recordings, works with the transcript |
| Viewer | Meeting participant | Reads the results |
| Administrator | IT staff | Manages users, sees diagnostics and the audit log, does not read meeting content |
| Auditor | Compliance or security officer | Reads the audit log only |

## Expected outcomes

- A working system on a single server, with an automated test showing that its internal containers cannot reach the internet.
- An evaluation report: word error rate by language, diarization error rate, action-item F1 and processing speed. Targets are in the [verification plan](docs/09-verification-plan.md).
- Minutes with action items that can be checked against the recording and exported.

## Team and responsibilities

| Member | Track | Responsibilities | GitHub |
|---|---|---|---|
| Yerassyl Jetibay (SE-2433) | A — Platform & Data | Backend, database, security, CI/CD, deployment | [iloveeroha](https://github.com/iloveeroha) |
| Assanali Yessenbekov (SE-2416) | B — UX & Quality | User research, UI/UX, frontend, end-to-end and usability testing | [Zuki1337](https://github.com/Zuki1337) |
| Zhanassyl Sherkenov (SE-2433) | C — Local AI | Speech recognition, diarization, LLM pipeline, model evaluation | [KovyColor](https://github.com/KovyColor) |

**Supervisor:** Almas Ospanov, Senior Lecturer, School of Software Engineering.

In the Git history, `iloveeroha` and `erasyl` are Yerassyl Jetibay, `Zuki1337` is Assanali Yessenbekov, and `KovyColor` is Zhanassyl Sherkenov.

## Scope

### In scope (MVP)

- Upload of a recording with confirmed consent of the participants
- Transcription in Kazakh, Russian and English, with speakers
- Transcript review and editing
- Action items with supporting quotes and audio playback
- Export to DOCX and Markdown
- Sign-in, four roles and separate workspaces
- Deployment on one server with Docker Compose and no outbound traffic

### Out of scope

- Live transcription during a meeting
- Video and screen-share analysis
- Joining online calls as a bot
- Calendar integration
- Mobile apps
- Multi-server or Kubernetes deployment

## Current status

As of 27 December 2026. Pre-defense 2 is planned for January 2027.

### Application

| Part | Status |
|---|---|
| Sign-in, four roles, workspaces, user management | Working |
| Append-only audit log | Working |
| Upload with consent and file-type check, job queue, live progress | Working |
| Web interface in Kazakh, Russian and English | Working |
| Zero-egress test | Working |
| Speech recognition | **Stub**: returns ready-made phrases, whatever is in the recording |
| Speaker diarization | Stub by default; a local pyannote.audio service is included and [switched on separately](src/diarization/README.md) |
| Summary and action items | Not built; only the client for a local LLM exists |
| Transcript editing, speaker renaming, audio playback | Not built |
| DOCX and Markdown export | Not built |
| HTTPS (TLS) | Not set up; the application is served over HTTP on the local machine |

### Documentation

| # | Component | Status |
|---|---|---|
| 1 | [Project proposal](docs/01-proposal.md) | Written; supervisor's comments open |
| 2 | [Evidence of relevance](docs/02-relevance/README.md) | Interview plan, guide and consent form ready; no interviews held yet |
| 3 | [Literature review](docs/03-literature-review.md) | 8 sources with a reference list; at least 12 are required |
| 4 | [Existing systems](docs/04-existing-systems.md) | Written; supervisor's comments open |
| 5 | [Technology comparison](docs/05-technology-comparison.md) | Written; supervisor's comments open |
| 6 | [Requirements](docs/06-requirements.md) | Written; priorities not added yet |
| 7 | [Architecture](docs/07-architecture.md) | Written; [use-case diagram](docs/diagrams/src/usecase.mermaid) added, context and component diagrams missing |
| 8 | [UX scenarios](docs/08-ux/README.md) and [Figma prototype](docs/08-ux.md) | Scenarios and link added; screen exports missing |
| 9 | [Verification and evaluation plan](docs/09-verification-plan.md) | Written; no model measurements yet |
| 10 | [Project management and risks](docs/10-project-management.md) | Partial: the risk register is unfinished |
| 11 | [Supervisor feedback](docs/11-supervisor-feedback.md) | Reviews R1 and R2 recorded; team responses not filled in |

## Selected technologies

| Area | Choice | State |
|---|---|---|
| Backend | Python, FastAPI | In use |
| Database and job queue | PostgreSQL 18 | In use |
| Frontend | React 19, TypeScript, Vite | In use |
| Deployment | Docker Compose, Caddy | In use |
| Speech recognition | faster-whisper | Planned; to be confirmed by measurements |
| Diarization | pyannote.audio 4.x | Service included, off by default |
| Summary and action items | Local LLM through Ollama or llama.cpp | Planned; model not chosen |

The alternatives considered are in the [technology comparison](docs/05-technology-comparison.md).

## Setup, run and test

You need Docker with Compose v2, and Python 3 for the end-to-end test. The first build downloads images and packages from the internet. No GPU is needed.

1. Create the settings file:

   ```bash
   cp .env.example .env
   ```

2. In `.env`, set `ADMIN_PASSWORD` (at least 10 characters) and change `POSTGRES_PASSWORD`. There is no default administrator password: if it is empty, nobody can sign in.

3. Build and start:

   ```bash
   docker compose up -d --build --wait
   ```

4. Open <http://localhost:8080> and sign in as `admin` with your password. An administrator cannot upload or read meetings, so create a user with the Member role and sign in as that user to upload a recording.

With the application running, test it from Bash (on Windows, Git Bash or WSL):

```bash
set -a; . ./.env; set +a            # the test reads ADMIN_LOGIN and ADMIN_PASSWORD
python3 tests/e2e/smoke.py          # sign-in, roles, upload, queue, transcript, audit log
tests/egress/check_egress.sh        # api, worker and db have no route to the internet
```

The end-to-end test leaves two test users and one test meeting in the database.

To stop the application, run `docker compose down`. Adding `-v` also deletes the database and all recordings.

Unit tests, development without Docker and real diarization are described in [src/README.md](src/README.md). [CI](.github/workflows/ci.yml) runs the linter, unit tests, the end-to-end test and the zero-egress test on every pull request.

## Repository structure

```text
docs/          project documents 01–11 and diagram sources
prototype/     link to the UX prototype
src/api/       backend (FastAPI)
src/db/        database migrations
src/worker/    background worker for recordings
src/diarization/  local diarization service (optional)
src/web/       web interface (React)
tests/         end-to-end and zero-egress tests
compose.yaml   services and networks
```

## How we work

- Each piece of work has a task in YouTrack (project `LAM`). The branch, pull request and commits carry its number: `LAM-n`.
- Changes reach `main` through a pull request that a member of another track reviews, merged with a merge commit.
- History on `main` is never rewritten.
- Recordings, transcripts, passwords and model weights are never committed.

## Links

- [YouTrack board](https://yerassyl.youtrack.cloud/projects/LAM/issues)
- [Figma prototype](https://www.figma.com/proto/WrvojjrOfaiWsiqfOX1ti5/Untitled?node-id=2-9747&p=f&t=6v4DZqQQPoypXXye-1&scaling=min-zoom&content-scaling=fixed&page-id=0%3A1)
- [Supervisor feedback](docs/11-supervisor-feedback.md)

## Use of AI tools

Declared in [AI_USAGE.md](AI_USAGE.md), as required by the AITU Academic Policy (§50–53).
