# Local AI Meeting Assistant

<!-- One or two sentences: what the system does and for whom. -->

Group diploma project, Astana IT University, School of Software Engineering, 2026–2027.

**Topic:** Development of a Local AI-Based System for Automated Transcription, Summarization, and Action-Item Extraction from Corporate Meetings.

**Official Russian topic:** Разработка локальной системы на основе искусственного интеллекта для автоматической транскрибации, суммаризации корпоративных совещаний и выделения поручений

## Problem statement
<!-- 3–5 sentences. Every claim must be backed by evidence: interviews (INT-xx), observations (OBS-xx) or literature (LIT-xx).
     See docs/01-proposal.md and docs/02-relevance/findings.md. -->

## Target users
<!-- Who will use the system and in which organisations. Link to personas or findings. -->

## Expected outcomes
<!-- Measurable outcomes (system, evaluation report, pilot). Must match docs/01-proposal.md. -->

## Team and responsibilities

| Member | Track | Responsibilities | GitHub |
|---|---|---|---|
| Yerassyl Jetibay | A — Platform & Data | Backend, database, security, CI/CD, deployment | @<login> |
| Assanali Yessenbekov | B — UX & Quality | User research, UI/UX, frontend, e2e and usability testing, pilot | @<login> |
| Zhannasyl Sherkenov | C — Local AI | ASR, diarization, LLM pipeline, model evaluation | @<login> |

**Supervisor:** Almas Ospanov, Senior Lecturer, School of Software Engineering.

## Scope
### In scope (MVP)
<!-- Bullet list; must match the Must requirements in docs/06-requirements.md. -->
### Out of scope
<!-- At least 5 items. -->

## Current status

| Date | Stage | Status |
|---|---|---|
| 2026-10-24 | Analysis, design and planning checkpoint | <!-- done / in progress --> |

## Selected technologies
<!-- List only decisions already recorded in docs/05-technology-comparison.md and docs/adr/. -->

## Links
- YouTrack project: <URL>
- Documentation: [docs/](docs/)
- Prototype: <Figma/Penpot URL>
- Supervisor feedback log: [docs/11-supervisor-feedback.md](docs/11-supervisor-feedback.md)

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
A walking skeleton runs end to end: upload → PostgreSQL queue → worker with a fake ASR → transcript in the UI. Details: [src/README.md](src/README.md).

```bash
cp .env.example .env
docker compose up -d --build --wait      # UI on http://127.0.0.1:8080
python3 tests/e2e/smoke.py               # end-to-end test
tests/egress/check_egress.sh             # zero-egress test (with negative control)
```
CI (`.github/workflows/ci.yml`) runs lint, unit tests, the end-to-end test and the egress test on every pull request.

## Use of AI tools
Declared in [AI_USAGE.md](AI_USAGE.md) (AITU Academic Policy, §50–53).
