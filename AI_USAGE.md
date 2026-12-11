# Use of AI tools

AITU Academic Policy (§50–53): any use of AI in academic work must be open and declared; authors check the results and remain responsible.

| Date | Student | Tool | Purpose | Artifact / file | How the output was verified |
|---|---|---|---|---|---|
| October 2026 | Team 4 | GitHub Copilot / Copilot SDK in VS Code | Drafting and revising documentation, suggesting code structure and test cases | Repository documentation and implementation files | A team member checks every change against requirements, repository conventions and tests |
| October 2026 | Team 4 | Local AI meeting pipeline models | Transcription, diarisation, summarisation and action-item extraction during prototype evaluation | Evaluation outputs from consented recordings | Results are compared with reference annotations; errors and limitations are reported |
| October 2026 | Team 4 | LLM assistant | Brainstorming interview questions and editing English wording | `docs/02-relevance/` and related documentation | The team verifies privacy wording, multilingual requirements and bibliographic metadata against cited sources |
| 11.12.2026 | Zhanassyl Sherkenov (requested); rows for 01, 04, 05, 06, 07 to be confirmed by their owners | Claude (Anthropic), model Claude Opus 5.5, via Claude Code | Restoring the text of 01, 04, 05, 06, 07, 09 from commit `c81d54d` into the template v1.1 structure and revising it for R1 (SR1-05, 08, 09, 10, 11, 13); drafting ADR-001/002, the Mermaid diagrams, the README account table; finding and checking metadata (Crossref) of LIT-09…LIT-15 | `docs/01`, `03`, `04`, `05`, `06`, `07`, `09`, `docs/adr/`, `docs/diagrams/`, `docs/references.bib`, `README.md` | **To do by each owner before merge:** read the restored text, open every source and link (03, 04 §6), check each requirement and threshold, and confirm or correct it in the PR review. Experimental data (interviews, hardware, spike, hands-on checks) were not generated and are left as marked placeholders. |

No confidential meeting recordings, personal data, credentials or private institutional documents are entered into external AI services. The team remains responsible for all submitted content.
