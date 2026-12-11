# Project proposal

| Item | Content |
|---|---|
| Title (EN) | Development of a Local AI-Based System for Automated Transcription, Summarization, and Action-Item Extraction from Corporate Meetings |
| Title (RU) | Разработка локальной системы на основе искусственного интеллекта для автоматической транскрибации, суммаризации корпоративных совещаний и выделения поручений |
| Title (KZ) | Кеңестерді транскрипциялау мен тапсырмаларды автоматтандыруға арналған жергілікті ЖИ жүйесін әзірлеу |
| Product name | Local AI Meeting Assistant |
| Team (Team 4) | Yerassyl Jetibay, SE-2433, Track A — Platform & Data · Assanali Yessenbekov, SE-2416, Track B — UX & Quality · Zhanassyl Sherkenov, SE-2433, Track C — Local AI |
| Supervisor | Almas Ospanov, Senior Lecturer, School of Software Engineering, Astana IT University |
| Academic year | 2026/2027 |

Owner: Yerassyl Jetibay (Track A); reviewer: Assanali Yessenbekov.
Restored from commit `c81d54d` (22.10.2026) after the template overwrite in `4dfb730`, moved into the template v1.1 structure and revised for R1 comment SR1-05.

## 1. Problem statement

Organisations in Kazakhstan hold many internal meetings: department meetings, planning sessions, technical syncs. Turning a meeting into minutes and a list of assignments is usually done by hand by a secretary or the organiser. This takes time after every meeting, and assignments can be lost or recorded inaccurately (assumption A-01, to be checked in interviews INT-01 and INT-03, see [02-relevance](02-relevance/README.md)).

Cloud meeting assistants such as Otter.ai, Fireflies.ai and Microsoft Teams Copilot process the recording on the vendor's servers (see [04-existing-systems.md](04-existing-systems.md)). A recording of employees' voices is personal data under the Law of the Republic of Kazakhstan No. 94-V "On personal data and their protection": it may be collected and processed only with the consent of the people recorded, and it must be stored in a database located in Kazakhstan. Many banks, state bodies and universities therefore cannot send meeting audio to an external cloud (assumption A-02, INT-02).

Self-hosted tools exist (WhisperX, Meetily, Scriberr; see 04), but they are single-user transcription tools. They do not combine Kazakh–Russian recognition, a multi-user workspace with roles and an audit log, and action items whose every line can be checked against the recording. Kazakh speech recognition is still a weak point of general models (LIT-03, LIT-12), and large language models can produce assignments that were never said (LIT-08, LIT-15); both claims are to be measured on our own data in [09](09-verification-plan.md).

## 2. Target users

The user roles are defined once, in [06-requirements.md §1](06-requirements.md#1-role-model-the-same-in-01-06-07-and-08), and used in every document:

| Role | Who | Main need |
|---|---|---|
| Member | Meeting organiser or secretary | Minutes and action items with little manual editing |
| Viewer | Meeting participant | Read the minutes, play the place in the recording where a task was given |
| Administrator | IT administrator | Run the system on site, manage users, set data retention |
| Auditor | Compliance or information-security officer | See who did what with meeting data, without reading the content |

Target organisations: university administration (rectorate, dean's offices), banks and state bodies with confidentiality rules, and private companies that run regular team meetings. The interviews planned in 02 cover one respondent from each of these groups.

## 3. Aim

To design, build and evaluate an on-premises system that turns a recorded meeting in Kazakh, Russian or English into a speaker-attributed transcript and a list of action items, each linked to a verbatim quote in the recording, without sending any data outside the organisation's server.

## 4. Objectives

Dates are provisional and follow the milestone plan in [10-project-management.md](10-project-management.md). Targets follow [09-verification-plan.md](09-verification-plan.md); values marked *provisional* are fixed after the hardware inventory and feasibility spike (SR1-18).

| ID | Objective | Measure / evidence of achievement | Date | Track |
|---|---|---|---|---|
| O1 | Confirm the problem with target users. | ≥ 3 interviews with signed consent; each finding F-nn linked to a requirement in 06; manual minutes preparation time measured or estimated for ≥ 3 meetings. | Pre-defense 2 (January 2027) | B |
| O2 | Deploy the system on one server with verifiable zero egress. | `docker compose up` starts all services; the egress test SEC-01 passes 100 % and its negative control fails as expected; tested in CI on every PR. | Pre-defense 2 (January 2027) | A |
| O3 | Deliver the end-to-end *Must* path (06, D-05). | E2E-01, E2E-02 and E2E-03 pass on the full stack: upload with consent → transcript with speakers → edit → action items with quote playback → DOCX/Markdown export. | Pre-defense 2 (January 2027) | A, B, C |
| O4 | Reach usable recognition quality for Kazakh and Russian. | On the consented gold set: WER ≤ 25 % (kk), ≤ 20 % (ru), DER ≤ 20 % (*provisional*), reported per language with 95 % confidence intervals and compared with baseline B0. | March 2027 | C |
| O5 | Make action items verifiable. | 100 % of stored action items have a quote found in the cited segment; F1 of the B2 pipeline is higher than B1 on the gold set, with the difference and its confidence interval reported. | March 2027 | C |
| O6 | Show that the system is usable and handles the expected load. | SUS ≥ 68 with ≥ 5 participants outside the team; k6 test at 10 requests/s with p95 < 500 ms (NFR-07). | April 2027 | B, A |

## 5. Expected outcomes

1. A working on-premises system (Docker Compose) with the *Must* requirements of 06 implemented, its source code in this repository, and automated tests in CI.
2. An evaluation report: WER/CER and DER per language, action-item precision, recall and F1 for baselines B0–B2, processing speed on the reference hardware, load test and SUS results.
3. A consented evaluation set described by a manifest with checksums (recordings themselves are not stored in Git, D-06).
4. User documentation for administrators (installation, backup, retention) and for members.
5. The diploma report and the presentation.

## 6. Scope

### In scope
- Single-server deployment with Docker Compose; the worker and the LLM runtime have no internet access.
- Upload of recorded audio (WAV, MP3, M4A, OGG, WebM) with a consent step; browser recording (*Should*).
- Transcription in Kazakh, Russian and English with word timestamps; speaker diarization.
- Transcript review and editing; action items with verbatim quotes and audio playback.
- Export to DOCX and Markdown (PDF and JSON as *Should*).
- Authentication, the four roles of 06 §1, workspace isolation, append-only audit log, retention.
- Summary of the meeting (*Should*, planned for February 2027).

### Out of scope
1. Live transcription while the meeting is still going on (processing starts after the recording).
2. Video, screen sharing and slide recognition.
3. Joining Zoom, Teams or Google Meet calls as a bot.
4. Multi-server or Kubernetes deployment.
5. Calendar integration (Outlook, Google Calendar).
6. Mobile applications.
7. Electronic signature of minutes.
8. Training or fine-tuning our own speech models from scratch (only existing open models are evaluated and possibly adapted).

### Constraints and assumptions
- **Legal.** Recordings of voices are personal data under Law No. 94-V of 21 May 2013 "On personal data and their protection". The system requires recorded consent of the participants before upload (FR-02), stores data only on the organisation's server in Kazakhstan (NFR-10) and deletes it after the retention period (FR-17). The Law No. 230-VIII "On artificial intelligence" (in force since 18 January 2026) requires results created with AI to be labelled; the system marks AI-generated content until a user reviews it (FR-20).
- **Evaluation data.** Only recordings made with the written consent of everyone audible and public corpora with a checked licence (D-06). No recordings are committed to Git.
- **Local processing only.** No cloud APIs at runtime; models are downloaded once during installation.
- **Hardware.** Not yet confirmed. The hardware inventory of the three students is part of SR1-18; performance targets stay provisional until then.
- **Model licences.** pyannote `speaker-diarization-community-1` weights are gated on Hugging Face; LLM candidates have their own licences. Each licence is recorded in 05 before the model is used (D-07).
- **Time.** Two semesters; pre-defense 2 in January 2027 (provisional).
- **Assumptions** A-01 … A-06 are listed in 06 §0 and are checked in the interviews.

## 7. Engineering complexity

The project is hard for three concrete reasons, not because of the number of modules.

1. **Kazakh–Russian code-switched speech.** Speakers switch language inside a sentence. General multilingual models are trained mostly on other languages, and published Kazakh results are on read or crowdsourced speech, not on meetings (LIT-03, LIT-12, LIT-13). We have to measure where recognition fails, report results per language and choose models and settings by measurement on our own hardware.
2. **Attributing tasks to speakers with evidence.** An action item is useful only if it names who said it and can be checked. This needs word timestamps (ASR), speaker turns (diarization), alignment of the two, and an LLM extraction step whose output is accepted only if its quote is found in the transcript. Each step adds errors, and the combination must be evaluated as a whole (baselines B0–B2 in 09).
3. **Verifiable zero egress.** "Local" is easy to claim and hard to prove. The worker must reach the database and the file storage but never the internet. The network design (two internal networks) and an automated test with a negative control must show this on every change (NFR-01, ADR-002).

On top of this, the system runs long GPU jobs next to an interactive web application, so the job queue must survive worker crashes without losing or duplicating work (NFR-03).

Sources: the product concept, stack and module split follow supervisor guidance materials G-01 (student guidance), G-03 (checkpoint package and template v1.1) and G-05 (module table) by Almas Ospanov; the use of these materials and of AI tools is declared in [AI_USAGE.md](../AI_USAGE.md).
