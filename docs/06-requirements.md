# Requirements specification

Owner: Assanali Yessenbekov (Track B); all tracks contribute.
Restored from commit `c81d54d` (22.10.2026) after the template overwrite in `4dfb730`, moved into the template v1.1 structure and revised for R1 comment SR1-10 (see [11-supervisor-feedback.md](11-supervisor-feedback.md)).

Sources: supervisor guidance G-01 (MVP and stack), D-05 (priorities), D-06 (evaluation data), D-07 (model versions) by Almas Ospanov.

## 0. Conventions

**Priority (MoSCoW, decision D-05).** *Must* is the end-to-end path demonstrated at pre-defense 2: upload with consent → transcription with diarization → transcript review and editing → action items with evidence quotes and playback → DOCX/Markdown export, plus authentication with roles and zero egress. Browser recording, search, retention automation and PDF export are *Should*. Summarisation is *Should*, because the milestone plan schedules it for February 2027, after pre-defense 2.

**Source codes.**

| Code | Meaning |
|---|---|
| G-01, D-05, D-06 … | Supervisor guidance or decision, recorded in `11-supervisor-feedback.md` |
| LAW-PD | Law of the Republic of Kazakhstan No. 94-V of 21 May 2013 "On personal data and their protection" |
| LAW-AI | Law of the Republic of Kazakhstan No. 230-VIII "On artificial intelligence" (signed 17.11.2025, in force 18.01.2026) |
| LIT-nn | Literature review entry, [03-literature-review.md](03-literature-review.md) |
| A-nn | Assumption listed below. Not yet verified; each will be replaced by a finding F-nn from [02-relevance](02-relevance/findings.md) or dropped after the interviews INT-01…INT-03 |

**Assumptions (to be checked in interviews).**

| ID | Assumption | Checked by |
|---|---|---|
| A-01 | Meeting minutes and task lists are prepared manually and take noticeable time after each meeting. | INT-01, INT-03 |
| A-02 | Target organisations do not allow meeting audio or transcripts to be sent to external cloud services. | INT-02 |
| A-03 | Meetings are held in Kazakh, Russian or a mix of both; English occurs occasionally. | INT-01…03 |
| A-04 | Users want to check an action item against the exact place in the recording before they accept it. | INT-01, INT-03 |
| A-05 | A typical recording is shorter than 3 hours and smaller than 500 MB. | INT-01…03 |
| A-06 | About 5 % of daily users upload one recording of about 1 hour per day. | INT-01…03 |

**Verification methods.** `unit`, `integration`, `e2e`, `security`, `evaluation`, `performance`, `usability`, `inspection`. The test IDs (IT-01, E2E-01 …) are defined in [09-verification-plan.md](09-verification-plan.md) §4; requirement → module → test traceability is in [07-architecture.md](07-architecture.md) §5.

## 1. Role model (the same in 01, 06, 07 and 08)

| Role | Who | Can do |
|---|---|---|
| **Administrator** | IT administrator of the organisation | Manage users, roles and workspaces; set the retention period; delete any meeting; read the audit log; see job and model-run status. Does not need access to meeting content to do this. |
| **Member** | Meeting organiser or secretary | Upload or record a meeting (with consent), start, cancel and retry processing, edit the transcript and speaker names, accept, reject or edit action items, export, delete own meetings. |
| **Viewer** | Meeting participant | Read meetings shared with the workspace, play audio, export. No edits. |
| **Auditor** | Compliance or information-security officer | Read the audit log only. No access to audio, transcripts or summaries. |

Every user belongs to one workspace; all roles act only inside their own workspace (FR-16).

## 2. Functional requirements

| ID | Requirement | Priority (MoSCoW) | Acceptance criterion (measurable) | Verification method | Source | Use case |
|---|---|---|---|---|---|---|
| FR-01 | **Audio upload.** A Member uploads an audio file in WAV, MP3, M4A, OGG/Opus or **WebM/Opus** of up to 500 MB and 3 h. | Must | The container is identified by `ffprobe` (magic bytes), not by the file extension. A file with an unsupported container or a spoofed extension gets HTTP 415; a file over the limit gets HTTP 413. SHA-256 is computed while streaming and equals the checksum of the stored file. A WebM file produced by FR-03 is accepted. | integration (IT-01) | G-01, A-05 | UC-01 |
| FR-02 | **Consent before upload or recording.** Before a file is uploaded or a recording starts, the Member confirms that every audible participant agreed to the recording and its processing. | Must | Without the confirmation the API returns HTTP 422 and stores nothing. With it, a consent record (user, time, meeting, version of the consent text) is stored and linked to the meeting. The UI does not enable the upload or record button until the box is ticked. | integration (IT-02), e2e (E2E-01) | LAW-PD (consent of the data subject), D-05, D-06 | UC-01, UC-02 |
| FR-03 | **Browser recording.** A Member records a meeting in the browser with the MediaRecorder API, pauses, resumes and submits it. | Should | The recording is produced as WebM/Opus and accepted by FR-01 (this resolves the WebM contradiction noted in SR1-10c). Pause and resume do not create a second file. | e2e (E2E-04) | G-01 | UC-02 |
| FR-04 | **Pre-processing and voice activity detection.** The worker converts audio to 16 kHz mono WAV and excludes silences longer than 500 ms from ASR input. | Must | On a synthetic clip with known speech and silence intervals, speech boundaries are detected within ±100 ms, and a silence-only clip yields zero ASR segments. | unit (UT-01) | G-01 | UC-04 |
| FR-05 | **Speech recognition with word timestamps.** The worker transcribes Kazakh, Russian and English speech and records the language of each segment. | Must | Each word has `start_ms`, `end_ms`, text and probability; each segment has a language code. Quality targets (WER/CER per language) are in NFR-13 and 09 §1. | integration (IT-11), evaluation (EVAL-01) | G-01, LIT-03, LIT-04, LIT-09, A-03 | UC-04 |
| FR-06 | **Speaker diarization and alignment.** The worker separates speakers and assigns every word to the speaker turn with the largest time overlap. | Must | Every segment has exactly one speaker label (`SPEAKER_00` …). The alignment function returns the expected labels on hand-made fixtures, including overlapping turns. DER target: NFR-13. | unit (UT-02), evaluation (EVAL-02) | G-01, LIT-10, D-07 | UC-04 |
| FR-07 | **Processing progress.** The Member sees the current stage of processing without reloading the page. | Should | Each stage change (preprocess, transcribe, diarize, extract, summarise, done/failed) reaches the browser over SSE within 2 s of being written to the database. | integration (IT-03), e2e (E2E-01) | G-01 | UC-03 |
| FR-08 | **Cancel and retry.** A Member cancels a queued or running job and retries a failed one. | Should | A cancelled job stops before its next stage and is marked `cancelled`; a retried job restarts from the first stage with a new attempt number; the previous attempt's error code is kept. | integration (IT-03) | SR1-10b | UC-03 |
| FR-09 | **Transcript review and editing.** A Member edits segment text and renames a speaker once for the whole transcript. | Must | The AI output is kept in a separate column and can be shown next to the edit; renaming a speaker changes every segment of that speaker; every edit writes one audit event without the segment text. | integration (IT-06), e2e (E2E-02) | G-01, A-01 | UC-04 |
| FR-10 | **Action items with evidence.** The worker extracts action items, each with an assignee (speaker or "not stated"), a description, a deadline if stated, and a verbatim quote with the segment ID and timestamps. | Must | The validator accepts an item only if its quote, after Unicode and whitespace normalisation, is a substring of the cited segment; otherwise the item is rejected and counted. Relative deadlines ("by Friday") are resolved against the meeting date. Quote validity of stored items = 100 % (EVAL-03). | unit (UT-03), evaluation (EVAL-03) | G-01, A-04, LIT-08 | UC-05 |
| FR-11 | **Action-item review with playback.** A Member accepts, rejects or edits each action item; clicking the quote plays the audio from the quote's start. | Must | Playback starts within ±0.5 s of the quote's `start_ms`. Only accepted items are exported. Every decision writes an audit event. | e2e (E2E-03) | A-04, D-05 | UC-05 |
| FR-12 | **Summary.** The worker produces a structured summary (agenda, decisions, open questions) using map-reduce over transcript chunks. | Should (planned for February 2027) | The output validates against the JSON schema in `prompts/summary.json`; every decision cites at least one segment ID. | unit (UT-04), evaluation (EVAL-04) | G-01, LIT-02, LIT-01 | UC-06 |
| FR-13 | **Export of minutes.** Members and Viewers export a meeting as DOCX and Markdown (*Must*), PDF and JSON (*Should*). | Must (DOCX, MD); Should (PDF, JSON) | The DOCX file opens with `python-docx` and contains, in this order: header (title, date, participants), accepted action items with quotes and timestamps, speaker-attributed transcript, and the AI notice of FR-20. The Markdown file has the same sections as headings. | integration (IT-07) | G-01, D-05 | UC-07 |
| FR-14 | **Authentication.** Users sign in with a login and password; sessions follow [ADR-001](adr/ADR-001-authentication-and-sessions.md). | Must | Requests without a valid session get HTTP 401; a session expires after 8 h of inactivity; sign-out invalidates the session on the server. | integration (IT-04), security (SEC-03) | D-05, SR1-10b | UC-00 |
| FR-15 | **Role enforcement.** The API enforces the role model of §1 on every endpoint. | Must | For every role × endpoint pair in the permission matrix, the API returns the expected status (e.g. Viewer `PATCH /segments/{id}` → 403; Auditor `GET /meetings/{id}` → 403). The matrix test covers 100 % of endpoints. | integration (IT-04), e2e (E2E-05) | D-05, SR1-05b | UC-09 |
| FR-16 | **Workspace isolation.** A user can reach only the meetings of their own workspace. | Must | A request for a meeting of another workspace returns HTTP 404 (no information about its existence). | integration (IT-05) | G-01 | UC-09 |
| FR-17 | **Retention and deletion.** An Administrator sets a retention period per workspace; meetings older than the period are deleted automatically. Members delete their own meetings; Administrators delete any. | Should | After the retention period, the audio file, transcript, summary and action items are deleted within 24 h; the audit log keeps only the meeting ID, the time and the reason. A manual deletion removes the same data immediately. | integration (IT-08) | LAW-PD (data kept no longer than the purpose needs), D-05 | UC-10 |
| FR-18 | **Audit log and viewer.** Sign-ins, role changes, uploads, edits, exports and deletions are logged; Auditors and Administrators filter the log by user, action and date. | Should | Each listed action creates exactly one event with actor, action, object ID and time, and no meeting content. The viewer returns the filtered events of the last 30 days in under 2 s for 100 000 events. | integration (IT-09) | SR1-10b, G-01 | UC-11 |
| FR-19 | **Search.** Members and Viewers search transcripts in their workspace, including misspelled words. | Should | A query with one wrong letter still finds a Kazakh or Russian word that occurs in a transcript (`pg_trgm`); each result links to the segment and plays it. | integration (IT-10) | G-01, D-05 | UC-08 |
| FR-20 | **Marking AI output.** Transcripts, action items and summaries produced by the models are marked as AI-generated until a user reviews them. | Must | The UI shows an "AI-generated, check before use" badge on unreviewed content; every export contains a notice stating which parts were AI-generated and which were reviewed by a user. | integration (IT-07), e2e (E2E-03) | LAW-AI (labelling of AI-created results) | UC-05, UC-06, UC-07 |

## 3. Non-functional requirements

| ID | Category | Priority (MoSCoW) | Requirement | Threshold | Measurement method | Source | Owner track |
|---|---|---|---|---|---|---|---|
| NFR-01 | Confidentiality | Must | No audio, transcript or prompt leaves the server. The worker and the LLM runtime have no route to the internet. | Outbound connection attempts from the worker and LLM containers to a public IP and to a public DNS name fail (connection refused, unreachable or timeout) in 100 % of attempts; the **negative control** (the same test on a container attached to a non-internal network) succeeds, which shows the test can detect egress. | security (SEC-01), see [ADR-002](adr/ADR-002-egress-control.md) | A-02, G-01 | A |
| NFR-02 | Performance | Should | Processing time of one meeting. | **Provisional:** combined real-time factor (RTF) ≤ 0.5 on the reference hardware. The value and the reference hardware are fixed after the hardware inventory and spike (SR1-18); until then no GPU model is assumed. | performance (PERF-02) | SR1-10d, SR1-18 | C |
| NFR-03 | Reliability | Must | Worker failures do not corrupt or lose jobs. | A worker killed during a job releases it after the lease timeout (≤ 5 min) and another worker completes it; failed jobs store a **machine error code and stage name only**, never a stack trace or content (SR1-10e); transient database errors are retried with exponential backoff (max 5 attempts). | integration (IT-03) | SR1-10e | A |
| NFR-04 | Auditability | Must | The audit log cannot be changed. | `UPDATE` and `DELETE` on `audit_log` are rejected by a database trigger, also for the application's own database role. | integration (IT-09) | G-01 | A |
| NFR-05 | Internationalisation | Must | The UI is available in Kazakh, Russian and English. | 0 hard-coded UI strings (lint rule); the three catalogues `kk.json`, `ru.json`, `en.json` have identical key sets (CI check). | inspection (I18N-01) | A-03 | B |
| NFR-06 | Accessibility | Should | The five key screens (upload with consent, progress, transcript, action items, export) meet WCAG 2.2 level AA. | 0 serious or critical axe-core violations on each screen, and every action reachable with the keyboard alone (manual check). | e2e (A11Y-01) | SR1-12 | B |
| NFR-07 | Capacity | Should | The system serves about 1 000 users per day (supervisor guidance). | Derived load: 1 000 users × ~30 API requests/day ≈ 30 000 requests in an 8-hour working day ≈ 1 request/s on average; with a peak factor of 5 → **5 requests/s**. Target: p95 latency < 500 ms and < 1 % errors at 10 requests/s (2× margin) for non-upload endpoints. Processing load: with A-06, ≈ 50 hours of audio per day, so one worker needs RTF ≤ 0.48 to keep up within 24 h; if NFR-02 cannot reach that, a second worker is required. | performance (PERF-01) | G-01 guidance on 1 000 users/day, A-06 | A |
| NFR-08 | Abuse protection | Must | Upload limits and rate limiting are enforced by the API (core Caddy has no rate limiter). | Files > 500 MB or > 3 h → HTTP 413; more than 20 uploads per user per hour → HTTP 429; more than 5 failed sign-ins in 15 min → account locked for 15 min. | integration (IT-01), security (SEC-03) | SR1-10b, SR1-11b | A |
| NFR-09 | Privacy in logs | Must | Application logs contain no meeting content. | A pipeline run on a clip containing a unique canary phrase produces 0 occurrences of that phrase in container logs, job error fields and metrics. | security (SEC-02) | SR1-10b, LAW-PD | A |
| NFR-10 | Data location | Must | Personal data (audio, transcripts, user accounts) is stored only on the organisation's own server in Kazakhstan. | Deployment uses only local volumes and the local PostgreSQL; there is no configuration option for cloud storage. Checked by inspection of the compose file and the egress test. | inspection, security (SEC-01) | LAW-PD (storage of personal data in the Republic of Kazakhstan) | A |
| NFR-11 | Usability | Should | The main path is easy to learn. | With ≥ 5 participants outside the team: SUS ≥ 68, and ≥ 80 % complete "upload with consent → find an action item → play its quote → export DOCX" without help. | usability (USAB-01) | SR1-10b, INF-08 | B |
| NFR-12 | Security | Must | Credentials and sessions are protected. | Passwords stored with Argon2id; session cookies `HttpOnly`, `Secure`, `SameSite=Strict`; TLS terminated at the edge proxy; no default passwords in images. | security (SEC-03) | ADR-001 | A |
| NFR-13 | AI quality | Should | Recognition and diarization are good enough to edit rather than retype. | **Provisional, to be fixed after the spike (SR1-18):** WER ≤ 20 % (ru), ≤ 25 % (kk), DER ≤ 20 % on the consented gold set; reported per language with 95 % confidence intervals. | evaluation (EVAL-01, EVAL-02) | LIT-03, LIT-09, LIT-10, D-06 | C |

## 4. Changes against the 22.10.2026 version

- Priorities, sources and verification methods added to every requirement (SR1-10a).
- Added: consent (FR-02), cancel and retry (FR-08), authentication (FR-14), role enforcement (FR-15), retention and deletion (FR-17), audit-log viewer (FR-18), AI-output marking (FR-20), capacity (NFR-07), upload and rate limits (NFR-08), logs without content (NFR-09), data location (NFR-10), usability (NFR-11), session security (NFR-12), AI quality (NFR-13) (SR1-10b).
- WebM/Opus accepted by FR-01, so browser recordings are no longer rejected (SR1-10c).
- FR-09 "open cleanly" replaced by a structural check (now FR-13); NFR-05 split into i18n and WCAG 2.2 AA (NFR-06); NFR-02 marked provisional with no assumed GPU (SR1-10d).
- Stack traces removed from NFR-03 (SR1-10e).
- One role model with four roles, used in all documents (SR1-05b).
