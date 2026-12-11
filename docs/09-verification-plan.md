# Verification and evaluation plan

Owner: Zhanassyl Sherkenov (Track C).
Restored from commit `c81d54d` (22.10.2026) after the template overwrite in `4dfb730`, moved into the template v1.1 structure and revised for R1 comment SR1-13 (baselines B0–B2, datasets, statistics, hardware, load model, SUS, egress negative control).

**Status of the numbers.** All AI quality targets below are **provisional** until the feasibility spike (SR1-18, `eval/spike/README.md`) gives first measurements on our hardware. Numbers that came from the 22.10 draft without a source are now labelled *assumption, to be replaced by our measurement*.

## 1. Objectives → metrics

| Objective (01 §4) | Metric | Threshold | Procedure | Owner |
|---|---|---|---|---|
| O2 Zero egress | Share of blocked outbound attempts from `worker` and `llm` | 100 % blocked; negative control must succeed | SEC-01 (§5) in CI on every PR | Yerassyl |
| O3 *Must* path | E2E-01…E2E-03 pass rate | 100 % on the full stack with fake engines | Playwright in CI (§6) | Assanali |
| O4 ASR quality | WER (ru, en), WER and CER (kk, mixed) | Provisional: WER ≤ 20 % ru, ≤ 25 % kk | EVAL-01 on the gold set (§3), per language, 95 % CI | Zhanassyl |
| O4 Diarization | DER (collar 0.25 s, overlap counted) | Provisional: ≤ 20 % | EVAL-02 with `pyannote.metrics` | Zhanassyl |
| O5 Verifiable action items | Quote validity of stored items | 100 % | EVAL-03, programmatic substring check | Zhanassyl |
| O5 Action-item extraction | Precision, recall, F1 against annotated items | B2 F1 > B1 F1, difference reported with 95 % CI | EVAL-03 (§7) | Zhanassyl |
| — Summary (*Should*) | Human rating of coverage of decisions (1–5) and ROUGE-L as a secondary metric | Reported, no fixed target yet | EVAL-04 | Zhanassyl |
| — Processing speed | Real-time factor (processing time / audio duration), per stage and total | Provisional: total RTF ≤ 0.5 (NFR-02) | PERF-02 on the reference hardware | Zhanassyl |
| O6 Load | p95 latency, error rate | p95 < 500 ms, < 1 % errors at 10 req/s (NFR-07) | PERF-01 (k6) | Yerassyl |
| O6 Usability | SUS score; task completion | SUS ≥ 68; ≥ 80 % completion (NFR-11) | USAB-01 (§6) | Assanali |

## 2. Baseline solutions for comparison

The system is compared with simpler pipelines built from the same open models, so that each added component has to show its value on the same data and hardware.

| ID | Baseline | What it contains | What it is compared on | Why it is a fair baseline |
|---|---|---|---|---|
| **B0** | Plain open-source pipeline | faster-whisper (same model size as ours) + pyannote `community-1`, or WhisperX (LIT-11) with default settings; no language hints, no VAD tuning, no alignment changes | WER/CER, DER, RTF | It is what a team could install in one day from public tools; our ASR/diarization choices must beat or match it. |
| **B1** | Single-prompt LLM extraction without the validator | The transcript of B0 or ours, one prompt to the same local LLM asking for action items with quotes; output stored as is | Action-item P/R/F1, quote validity, share of invented items | It isolates the effect of our map-reduce chunking and the deterministic validator. |
| **B2** | Our pipeline | Map-reduce extraction over speaker-tagged chunks + the validator WRK-11 (FR-10) | Same as B1 | The proposed solution. |
| B-manual | Manual minutes | Time a person needs to write minutes for the same meeting (from interviews / observation, 02) | Minutes of work per meeting | Shows the practical effect on the user (O1). |

Reference numbers from the 22.10 draft, kept only as context:

| Metric | 22.10 value | Status |
|---|---|---|
| WER of Whisper-base on meetings | ~18–20 % | Assumption, to be replaced by our B0 measurement |
| ROUGE-1 / ROUGE-L of a summariser | 0.35 / 0.28 | Assumption, to be replaced by our measurement |
| Action-item P / R / F1 | 0.65 / 0.60 / 0.62 | Assumption, to be replaced by our B1 measurement |
| Invented quotes of an unconstrained LLM | ~15 % | Assumption, to be replaced by our B1 measurement |
| DER of spectral clustering | ~20 % | Assumption, to be replaced by our B0 measurement |

## 3. Measurement conditions

### 3.1 Reference hardware
To be filled from the hardware inventory (SR1-18). The final evaluation is run on one fixed machine, reported with CPU, RAM, GPU and VRAM, OS, driver/CUDA version and all library and model versions.

| Student | CPU | RAM | GPU / VRAM | OS |
|---|---|---|---|---|
| Yerassyl Jetibay | *to fill* | *to fill* | *to fill* | *to fill* |
| Assanali Yessenbekov | *to fill* | *to fill* | *to fill* | *to fill* |
| Zhanassyl Sherkenov | *to fill* | *to fill* | *to fill* | *to fill* |

### 3.2 Datasets (D-06)

| Set | Content | Languages | Size (planned) | Licence / consent | Use |
|---|---|---|---|---|---|
| **Gold set (own)** | Role-play meetings of the team and volunteers, 3–6 speakers, recorded with the written consent of everyone audible | kk, ru, en, mixed kk/ru | ≥ 3 h in total: ≥ 1 h kk, ≥ 1 h ru, ≥ 0.5 h mixed, ≥ 0.5 h en | Signed consent forms kept outside Git; only a manifest with SHA-256 checksums in `eval/datasets/manifest.csv` | All EVAL tests |
| Spike clips | 2–3 min kk and ru clips from the gold-set recordings | kk, ru | 2 clips | Same consent | SR1-18 spike |
| AMI Meeting Corpus (LIT-14) | Real multi-party meetings | en | Subset of test meetings | CC BY 4.0 (to be re-checked and recorded before use) | DER and English WER for comparison with published work |
| Kazakh Speech Corpus (LIT-13) | Read and crowdsourced Kazakh speech, not meetings | kk | Test split | Licence to be checked and recorded before use | Kazakh WER sanity check only; not representative of meetings |

### 3.3 Annotation
- Reference transcripts: written by one student and checked by a second student; speakers and turn boundaries marked in RTTM.
- Action items: two annotators mark items independently on ≥ 20 % of the gold set; agreement is reported (Cohen's κ on item presence per segment); disagreements are resolved and the guideline updated before annotating the rest.
- Annotation guideline (what counts as an action item, assignee, deadline) is kept in `eval/annotation-guide.md`.

### 3.4 Runs and statistics
- Each speed measurement is repeated 3 times; the median is reported.
- Quality metrics are computed per recording and per language; 95 % confidence intervals by bootstrap over recordings (1 000 resamples).
- B1 vs B2 and B0 vs ours are compared on the same recordings; the difference and its bootstrap CI are reported. A difference is called an improvement only if the CI does not include zero.
- All runs record model name, model file hash, prompt version and library versions in `model_runs` (WRK-13).

## 4. Test plan

### 4.1 Levels

| Level | Scope | Tools | Owner |
|---|---|---|---|
| Unit | Pure functions of the worker and API: preprocessing, VAD wrapper, alignment, chunking, validator, date resolution, permission checks | pytest, synthetic audio arrays, fake engines (`fakes.py`) | Zhanassyl (worker), Yerassyl (API) |
| Integration | API with a real PostgreSQL; job queue with two workers; exports | pytest + Testcontainers, httpx | Yerassyl |
| End-to-end | Full Docker Compose stack with fake AI engines | Playwright | Assanali |
| Security | Egress, logs, sessions, isolation | pytest inside containers, compose overrides | Yerassyl |
| Performance | API load, processing speed | k6; benchmark script | Yerassyl, Zhanassyl |
| Evaluation | AI quality on datasets | `jiwer`, `pyannote.metrics`, own scripts in `eval/` | Zhanassyl |
| Usability | Main path with real users | SUS questionnaire, task script | Assanali |

All unit, integration, e2e and security tests run in CI without a GPU (fake engines); evaluation and performance runs are executed on the reference hardware and their reports are committed.

### 4.2 Test catalogue

| Test ID | What it checks | Requirements |
|---|---|---|
| UT-01 | Pre-processing and VAD on synthetic speech/silence clips | FR-04 |
| UT-02 | Word-to-speaker alignment on fixtures with overlapping turns | FR-06 |
| UT-03 | Quote validator and relative-date resolver | FR-10 |
| UT-04 | Chunking and summary schema validation | FR-12 |
| IT-01 | Upload: all accepted containers incl. WebM, spoofed extension → 415, oversize → 413, SHA-256 match | FR-01, NFR-08 |
| IT-02 | Upload without consent → 422; consent record stored | FR-02 |
| IT-03 | Queue: two workers never claim the same job; lease expiry; cancel; retry; SSE stage events | FR-07, FR-08, NFR-03 |
| IT-04 | Role × endpoint permission matrix; 401 without session | FR-14, FR-15 |
| IT-05 | Cross-workspace requests → 404 | FR-16 |
| IT-06 | Transcript edit keeps the AI original and writes an audit event | FR-09 |
| IT-07 | DOCX/Markdown export structure and AI notice | FR-13, FR-20 |
| IT-08 | Retention job deletes expired data; audit keeps only ID and reason | FR-17 |
| IT-09 | Audit log: events created; `UPDATE`/`DELETE` rejected | FR-18, NFR-04 |
| IT-10 | Fuzzy search in kk/ru | FR-19 |
| IT-11 | Worker pipeline end to end with fake engines | FR-04 … FR-06, FR-10 |
| E2E-01 | Sign in → upload with consent → progress → transcript | FR-02, FR-07, UC-01, UC-03 |
| E2E-02 | Playback seek, segment edit, speaker rename | FR-09, UC-04 |
| E2E-03 | Accept/reject action items with quote playback → export | FR-11, FR-13, FR-20, UC-05, UC-07 |
| E2E-04 | Browser recording with pause/resume → upload | FR-03, UC-02 |
| E2E-05 | Viewer sees no edit controls and gets 403 on direct calls | FR-15 |
| SEC-01 | Egress test with negative control | NFR-01, NFR-10 |
| SEC-02 | Canary phrase absent from logs and error fields | NFR-09 |
| SEC-03 | Lockout, password hashing, cookie flags, session expiry | FR-14, NFR-08, NFR-12 |
| A11Y-01 | axe-core and keyboard check on five screens | NFR-06 |
| I18N-01 | Catalogue key parity; no hard-coded strings | NFR-05 |
| PERF-01 | k6 load test | NFR-07 |
| PERF-02 | RTF benchmark per stage | NFR-02 |
| EVAL-01 | WER/CER per language, B0 vs ours | FR-05, NFR-13 |
| EVAL-02 | DER, B0 vs ours | FR-06, NFR-13 |
| EVAL-03 | Action-item P/R/F1 and quote validity, B1 vs B2 | FR-10 |
| EVAL-04 | Summary rating and ROUGE-L | FR-12 |
| USAB-01 | SUS and task completion | NFR-11 |

## 5. Performance, security and reliability tests (track A)

- **SEC-01 egress test.** Inside the running `worker` and `llm` containers, a test tries (a) a TCP connection to a public IP on port 443, (b) a DNS lookup of a public name, (c) an HTTPS request to a public URL. The test passes only if all three fail. **Negative control:** the same test image is started on a non-internal network by a compose override; there the requests must succeed. If the negative control fails, the test environment itself is broken and the result is not accepted. See [ADR-002](adr/ADR-002-egress-control.md).
- **SEC-02 logs without content.** A clip with a unique canary phrase is processed; container logs, `jobs.error_code` and metrics are searched for the phrase; 0 hits expected.
- **Workspace isolation (IT-05)** and **append-only audit (IT-09)** as in the 22.10 version.
- **PERF-01 load model.** Derived from about 1 000 users per day (supervisor guidance), not 1 000 requests per day: ≈ 30 000 requests per 8-hour day ≈ 1 req/s average, ×5 peak = 5 req/s. The k6 scenario ramps to 10 req/s (2× margin) for 10 min with a mix of 60 % meeting/transcript reads, 20 % action-item updates, 10 % search, 10 % sign-in; uploads are tested separately with 5 parallel 100 MB uploads. Pass: p95 < 500 ms, < 1 % errors.
- **Reliability (IT-03).** A worker is killed during a job; the job must be completed by another worker after the lease timeout, with no duplicate results.

## 6. Usability and end-to-end tests (track B)

- E2E-01 … E2E-05 run on the full compose stack with fake engines in CI.
- **USAB-01.** ≥ 5 participants outside the team (consent obtained), one task script: upload with consent → find the action item assigned to a named person → play its quote → export DOCX. Measured: completion without help, time on task, SUS questionnaire (10 items) in the participant's language. Target SUS ≥ 68 (the commonly used average). Observations are recorded in `docs/08-ux/` and linked to requirements.
- **A11Y-01.** axe-core in Playwright on the five key screens; manual keyboard-only pass.

## 7. AI quality evaluation (track C)

1. **Spike (SR1-18).** faster-whisper `small` and `large-v3-turbo` on two 2–3-minute consented clips (kk, ru); RTF and a rough WER against a hand transcript; check that pyannote `community-1` (pyannote.audio 4.x, gated weights) runs. Exact commands and versions go to `eval/spike/README.md`. *Results: to be added by Zhanassyl after the run.*
2. **ASR (EVAL-01).** B0 vs our configuration (model size, language hint per segment, VAD settings). WER for ru/en; WER and CER for kk and mixed speech, because Kazakh is agglutinative and word-level errors overstate the editing effort (LIT-03). Text normalisation (case, punctuation, numbers) is fixed in a script and applied to both reference and hypothesis.
3. **Diarization (EVAL-02).** DER with `pyannote.metrics`, collar 0.25 s, overlapping speech counted; on the gold set and an AMI subset.
4. **Action items (EVAL-03).** B1 vs B2 on the same transcripts. An extracted item matches a gold item if it refers to the same task (judged by the annotation guideline) — precision, recall, F1. Quote validity = share of stored items whose quote is a substring of the cited segment (must be 100 % for B2 by construction; for B1 it shows how often an unconstrained model invents quotes).
5. **Summary (EVAL-04, *Should*).** Two students rate each summary for coverage of decisions and for unsupported statements (1–5); ROUGE-L against a reference summary is reported as secondary, because overlap metrics correlate poorly with human judgement for LLM summaries (LIT-15).
6. **Model selection (D-07).** LLM candidates (e.g. current Qwen and Llama family instruct models that fit the reference VRAM) are compared on EVAL-03 and RTF; `qwen2.5`/`llama3` stay only as baselines. Each model's licence is recorded in 05.
