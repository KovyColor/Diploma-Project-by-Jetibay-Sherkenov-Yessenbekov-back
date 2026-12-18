# Use of AI tools

AITU Academic Policy (§50–53): any use of AI in academic work must be open and declared; authors check the results and remain responsible.

| Date | Student | Tool | Purpose | Artifact / file | How the output was verified |
|---|---|---|---|---|---|
| October 2026 | Team 4 | GitHub Copilot / Copilot SDK in VS Code | Drafting and revising documentation, suggesting code structure and test cases | Repository documentation and implementation files | A team member checks every change against requirements, repository conventions and tests |
| October 2026 | Team 4 | Local AI meeting pipeline models | Transcription, diarisation, summarisation and action-item extraction during prototype evaluation | Evaluation outputs from consented recordings | Results are compared with reference annotations; errors and limitations are reported |
| October 2026 | Team 4 | LLM assistant | Brainstorming interview questions and editing English wording | `docs/02-relevance/` and related documentation | The team verifies privacy wording, multilingual requirements and bibliographic metadata against cited sources |
| December 2026 | Zhanassyl Sherkenov | Claude Code (Anthropic) | Generating the walking skeleton: API, worker with a fake ASR, web UI, Docker Compose, tests and CI | `src/`, `compose.yaml`, `tests/`, `.github/workflows/ci.yml` | Unit, end-to-end and zero-egress tests run locally and in CI; the team reviews the pull request before merging |
| December 2026 | Zhanassyl Sherkenov | Claude Code (Anthropic) | Implementing sign-in, roles and workspaces (FR-14…FR-16, ADR-001), user management, consent records and the append-only audit log | `src/api/app/auth.py`, `permissions.py`, `users.py`, `audit*.py`, `src/db/migrations/003_auth.sql`, `src/web/src/`, `tests/e2e/smoke.py` | Permission-matrix test over every endpoint × role, lockout, session-expiry and cookie-flag tests, end-to-end smoke test on the full Compose stack; the team reviews the pull request before merging |

No confidential meeting recordings, personal data, credentials or private institutional documents are entered into external AI services. The team remains responsible for all submitted content.
