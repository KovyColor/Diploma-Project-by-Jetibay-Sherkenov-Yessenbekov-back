# Local AI Meeting Assistant

An on-premises system that turns a recorded meeting in Kazakh, Russian or English into a speaker-attributed transcript and a list of action items, each linked to a verbatim quote in the recording, without sending any data outside the organisation's server. For meeting organisers and secretaries in organisations that cannot use cloud meeting assistants.

Group diploma project, Astana IT University, School of Software Engineering, 2026–2027.

**Topic:** Development of a Local AI-Based System for Automated Transcription, Summarization, and Action-Item Extraction from Corporate Meetings.

**Official Kazakh topic:** Кеңестерді транскрипциялау мен тапсырмаларды автоматтандыруға арналған жергілікті ЖИ жүйесін әзірлеу

**Official Russian topic:** Разработка локальной системы на основе искусственного интеллекта для автоматической транскрибации, суммаризации корпоративных совещаний и выделения поручений

## Problem statement
Minutes and assignments after internal meetings are written by hand (assumption A-01, to be checked in interviews). Cloud assistants process recordings on the vendor's servers, while recordings of employees' voices are personal data under the Law of the Republic of Kazakhstan No. 94-V and must stay in Kazakhstan with the participants' consent (A-02). Kazakh speech recognition is a known weak point of general models (LIT-03, LIT-12). Details: [01-proposal.md](docs/01-proposal.md), [02-relevance](docs/02-relevance/README.md).

## Target users
Members (organisers, secretaries), Viewers (participants), Administrators (IT) and Auditors (compliance) in university administration, banks, state bodies and companies. Role model: [06 §1](docs/06-requirements.md#1-role-model-the-same-in-01-06-07-and-08).

## Expected outcomes
See the objectives O1–O6 and expected outcomes in [01-proposal.md §4–5](docs/01-proposal.md#4-objectives): a working on-premises system with verified zero egress, an evaluation report (WER/DER per language, action-item F1 for baselines B0–B2, speed, load, SUS) and a consented evaluation set described by a manifest.

## Team and responsibilities

| Member | Track | Responsibilities | GitHub |
|---|---|---|---|
| Yerassyl Jetibay (SE-2433) | A — Platform & Data | Backend, database, security, CI/CD, deployment | [@iloveeroha](https://github.com/iloveeroha) |
| Assanali Yessenbekov (SE-2416) | B — UX & Quality | User research, UI/UX, frontend (React 19 + TypeScript), e2e and usability testing, pilot | [@Zuki1337](https://github.com/Zuki1337) |
| Zhanassyl Sherkenov (SE-2433) | C — Local AI | ASR, diarization, LLM pipeline, model evaluation | [@KovyColor](https://github.com/KovyColor) |

### GitHub accounts and commit identities

Every commit in the history maps to one student:

| GitHub login / commit author | Student | Notes |
|---|---|---|
| `iloveeroha` · `Yerassyl Jetibay` | Yerassyl Jetibay | Also the author `erasyl <erasyl@example.com>` of commit `c81d54d` (22.10.2026), made before the real name was set in Git. |
| `Zuki1337` | Assanali Yessenbekov | Commit `17d708c` (`Create 08-ux.md`) was made from this account. |
| `KovyColor` · `Zhanassyl Sherkenov` | Zhanassyl Sherkenov | Commit `4dfb730` shows the author name `KovyColor`; later commits use the real name. Same verified e-mail. |

From now on each student commits with their real name and a GitHub-verified e-mail (`git config user.name "…"`, `git config user.email "…"`).

**Supervisor:** Almas Ospanov, Senior Lecturer, School of Software Engineering.

## Scope
### In scope (MVP)
- Upload of recordings with a consent step; transcription (kk/ru/en) with speaker diarization
- Transcript review and editing; action items with verbatim quotes and audio playback
- DOCX and Markdown export; authentication, four roles, workspace isolation
- Single-server Docker Compose deployment with verified zero egress
### Out of scope
- Live transcription during the meeting
- Video and screen-share analysis
- Joining online calls as a bot
- Multi-server / Kubernetes deployment
- Calendar integration
- Mobile apps
- Electronic signature of minutes

## Current status

| Date | Stage | Status |
|---|---|---|
| 2026-10-24 | Analysis, design and planning checkpoint | Submitted; R2 verdict "not ready" (see [11](docs/11-supervisor-feedback.md)) |
| 2026-12 | Restoration of documents 01, 04, 05, 06, 07, 09 overwritten in `4dfb730`; R1 fixes | In progress |

### Components

| # | Component | Document | Status |
|---|---|---|---|
| 1 | Project proposal | [01-proposal.md](docs/01-proposal.md) | Restored and revised (SR1-05) |
| 2 | Evidence of relevance | [02-relevance/](docs/02-relevance/README.md) | Plan and materials; interviews pending |
| 3 | Literature review | [03-literature-review.md](docs/03-literature-review.md), [references.bib](docs/references.bib) | 15 sources (14 scientific) |
| 4 | Existing systems | [04-existing-systems.md](docs/04-existing-systems.md) | Restored and revised (SR1-08); hands-on check pending |
| 5 | Technology comparison | [05-technology-comparison.md](docs/05-technology-comparison.md), [ADRs](docs/adr/) | Restored and revised (SR1-09) |
| 6 | Requirements | [06-requirements.md](docs/06-requirements.md) | Restored and revised (SR1-10) |
| 7 | Architecture and diagrams | [07-architecture.md](docs/07-architecture.md), [diagrams](docs/diagrams/) | Context, use-case, component diagrams with sources and exports |
| 8 | UX / prototype | [08-ux.md](docs/08-ux.md), [08-ux/](docs/08-ux/README.md) | Figma link; exports pending |
| 9 | Verification and evaluation plan | [09-verification-plan.md](docs/09-verification-plan.md) | Restored and revised (SR1-13); spike results pending |
| 10 | Project management and risks | [10-project-management.md](docs/10-project-management.md) | Partial |
| 11 | Supervisor feedback | [11-supervisor-feedback.md](docs/11-supervisor-feedback.md) | R1, R2 recorded; team responses pending |

## Selected technologies
FastAPI (Python) API · PostgreSQL as database, job queue and search · faster-whisper + pyannote.audio 4.x + Ollama/llama.cpp (provisional until the spike) · server-side sessions ([ADR-001](docs/adr/ADR-001-authentication-and-sessions.md)) · internal Docker networks with a tested egress block ([ADR-002](docs/adr/ADR-002-egress-control.md)) · React 19 + TypeScript (proposed). See [05](docs/05-technology-comparison.md).

## Links
- YouTrack project: [LAM](https://yerassyl.youtrack.cloud/projects/LAM)
- Documentation: [docs/](docs/)
- Prototype: see [08-ux.md](docs/08-ux.md)
- Supervisor feedback log: [docs/11-supervisor-feedback.md](docs/11-supervisor-feedback.md)

## How we work
- One YouTrack task per piece of work (project `LAM`); branch `LAM-n-short-topic`, PR title and commit messages start with `LAM-n:`.
- No direct pushes to `main` (branch protection); every change goes through a PR reviewed and approved by a member of another track, merged with a merge commit.
- No force-push and no rewriting of history on `main`.
- Checkpoint tags are annotated and created only on the commit the supervisor accepts (e.g. `pre-defense-1`).

## Repository structure
```
docs/        proposal, relevance evidence, literature, comparisons, requirements, architecture, UX, plans
docs/diagrams/src     editable diagram sources;  docs/diagrams/export  readable exports (SVG/PNG)
docs/adr/    architecture decision records
src/         application code (by component) — from the implementation stage
tests/       automated tests and test materials
eval/        evaluation scripts and spikes (no raw recordings)
```

## Setup, run and test
<!-- Fill in as soon as runnable code exists. -->

## Use of AI tools
Declared in [AI_USAGE.md](AI_USAGE.md) (AITU Academic Policy, §50–53).
