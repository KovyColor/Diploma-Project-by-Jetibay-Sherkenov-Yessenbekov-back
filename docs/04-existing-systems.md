# Existing system comparison

Owner: Assanali Yessenbekov (Track B).
Restored from commit `c81d54d` (22.10.2026) after the template overwrite in `4dfb730`, moved into the template v1.1 structure and revised for R1 comment SR1-08: the own solution is no longer one of the compared systems, two self-hosted comparators are added, every cell has an evidence label and a source, and the gap statement is narrowed.

**Evidence labels.** **D** = documented by the vendor or project (documentation, README); **V** = vendor marketing claim; **O** = observed in our own test (§4); **N** = not specified in the sources we checked; **?** = not yet verified, to be checked by Assanali. Each D/V/N label refers to a source in §6 by its number, e.g. "D [3]". Access dates are given in §6.

> **Note for the team.** The web sources in §6 were collected with an AI assistant (declared in `AI_USAGE.md`). Before the review, Assanali opens every link, confirms the cell and either keeps or corrects it. Cells marked **?** are deliberately left open.

## 1. Selection of systems

| System | Category | Why it is relevant |
|---|---|---|
| Otter.ai | Cloud SaaS meeting assistant | Widely used meeting transcription and summary service; reference for features users expect. |
| Fireflies.ai | Cloud SaaS meeting assistant | Supports many languages including Russian and Kazakh; extracts tasks from meetings. |
| Microsoft Teams with Copilot | Enterprise cloud suite | Already used by many organisations; transcript and AI recap inside the meeting tool. |
| WhisperX | Open-source library / CLI | Local transcription with word alignment and pyannote diarization; the technical baseline B0 in 09. |
| Meetily (Community Edition) | Open-source desktop app, local | Local Whisper/Parakeet transcription with summaries through Ollama; closest "local meeting assistant". |
| Scriberr | Open-source self-hosted web app | Self-hosted transcription with speaker detection and a web UI in Docker; closest self-hosted server tool. |

## 2. Criteria

Each criterion is derived from our requirements in [06](06-requirements.md).

| ID | Criterion | How it is assessed | Related requirements |
|---|---|---|---|
| K1 | Deployment and data location | Where audio and transcripts are processed and stored | NFR-01, NFR-10 |
| K2 | Works without internet at runtime | Can processing run with no outbound connection | NFR-01 |
| K3 | Kazakh and Russian speech | Listed as supported languages; quality is measured separately | FR-05, NFR-13 |
| K4 | Speaker diarization | Speakers labelled in the transcript | FR-06 |
| K5 | Action items with evidence | Tasks extracted and linked to a quote / time in the recording | FR-10, FR-11 |
| K6 | Multi-user workspace with roles and audit log | Several users, roles, record of actions | FR-14 … FR-18 |
| K7 | Retention and deletion controls | Configurable automatic deletion | FR-17 |
| K8 | Export of minutes | DOCX / Markdown / PDF | FR-13 |
| K9 | Licence and cost | Open-source licence or paid subscription | 01 §6 constraints |

## 3. Comparison matrix

| Criterion | Otter.ai | Fireflies.ai | MS Teams + Copilot | WhisperX | Meetily (Community) | Scriberr | Proposed system (target, not an existing system) |
|---|---|---|---|---|---|---|---|
| K1 Deployment | Vendor cloud — D [1] | Vendor cloud — D [2] | Microsoft 365 cloud — D [3] | Local library/CLI — D [5] | Local desktop app; summaries can also be sent to cloud LLM APIs — D [6] | Self-hosted, Docker CPU/CUDA images — D [7] | On-premises Docker Compose (01 §6) |
| K2 Offline runtime | No — D [1] | No — D [2] | No — D [3] | Yes, after models are downloaded — D [5] | Yes with local Ollama — D [6] | Yes with local models — D [7] | Yes, verified by SEC-01 (NFR-01) |
| K3 kk / ru | ru yes, kk not listed — D [1] | ru and kk listed — D [2] | ? (multilingual recognition page lists neither ru nor kk; full Copilot list to check) — [3], [4] | Depends on the Whisper model; word alignment needs a phoneme model per language, kk not listed — D [5] | Depends on Whisper/Parakeet model — N [6] | Depends on model (Whisper, Parakeet, Canary) — N [7] | kk, ru, en, measured per language (EVAL-01) |
| K4 Diarization | Yes — V [1] | Yes — V [2] | Yes (speaker attribution in Teams transcript) — ? [3] | Yes, pyannote `community-1`; "far from perfect" by its own README — D [5] | Unclear: described in repo text, listed as "coming soon" for PRO — D [6] | Yes ("smart speaker detection") — D [7] | Yes, pyannote 4.x (FR-06) |
| K5 Action items with evidence | Action items, no quote check documented — ? [1] | Tasks extracted, no quote check documented — ? [2] | Recap with tasks, no quote check documented — ? [3] | No (transcription only) — D [5] | Not mentioned — N [6] | Summaries and chat, no action items mentioned — N [7] | Yes, verbatim quote + timestamp, validator (FR-10) |
| K6 Multi-user, roles, audit | Team plans — ? [1] | Team plans — ? [2] | Microsoft 365 tenant roles — ? [3] | No — D [5] | Not described for Community; team edition is paid PRO — D [6] | Single login (JWT secret); multiple users not described — N [7] | 4 roles, workspaces, append-only audit (FR-14 … FR-18) |
| K7 Retention | ? [1] | ? [2] | Microsoft 365 retention policies — ? [3] | Manual (files on disk) — D [5] | N [6] | N [7] | Configurable per workspace (FR-17) |
| K8 Export | ? [1] | ? [2] | ? [3] | Subtitle files (SRT …) — D [5] | PDF/DOCX/MD listed for PRO only — D [6] | N [7] | DOCX, MD (*Must*), PDF, JSON (*Should*) (FR-13) |
| K9 Licence / cost | Paid subscription, free tier — ? [1] | Paid subscription, free tier — ? [2] | Paid Microsoft 365 + Copilot licence — ? [3] | BSD-2-Clause; diarization model CC BY 4.0, gated — D [5] | MIT — D [6] | MIT; development paused by the maintainer — D [7] | Open source (licence to choose, SR1-02) |

## 4. Own tests

The hands-on check required by SR1-08 has **not been done yet**. Nothing in this section is a result.

| Test ID | System | Sample used (public or consented) | Date | Result |
|---|---|---|---|---|
| OWN-01 | Meetily **or** Scriberr (one is enough; Scriberr is closer to our server setup) | 2-minute kk/ru clip recorded with the consent of everyone audible (same clip as the SR1-18 spike) | *to do* | *To be filled by Assanali: installation steps and time, whether it ran offline, transcript quality by eye, speaker labels, screenshots in `docs/04-existing-systems/`.* |
| OWN-02 | WhisperX (baseline B0) | Same clip | *to do* | *Filled from the spike / EVAL-01 run by Zhanassyl.* |

## 5. Gap and justification

The 22.10 version claimed that "there is no turnkey, self-hosted meeting assistant". That is not true: Meetily and Scriberr are self-hosted and run local models, and WhisperX gives local transcription with diarization. The gap we can support with the evidence above is narrower:

1. **Kazakh–Russian code-switching measured on meetings.** The cloud systems list Russian (all) and Kazakh (Fireflies), and the open tools depend on Whisper-family models, but none publishes results for mixed kk/ru meeting speech. We measure it (EVAL-01). *This is a measurement gap, not a proof that the others are worse.*
2. **Action items with verifiable evidence.** None of the six sources documents that an extracted task is checked against a verbatim quote and a timestamp in the recording (K5).
3. **A multi-user workspace with roles, audit and retention that runs on one's own server.** The self-hosted tools are single-user or reserve team features for paid editions (K6, K7).
4. **Verified zero egress.** Local tools can run offline, but none ships a test that proves the processing containers cannot reach the internet (K2, NFR-01).

Cells marked **?** must be checked before this justification is final; if a comparator turns out to have one of these features, the corresponding point is removed.

## 6. Sources

| # | Source | Accessed |
|---|---|---|
| 1 | Otter.ai, "Otter.ai announces its biggest multilingual leap yet: 27 new languages", blog, 10.11.2026. https://otter.ai/blog/otter-ai-announces-its-biggest-multilingual-leap-yet-27-new-languages-and-multilingual-capabilities | 11.12.2026 |
| 2 | Fireflies.ai, "Learn about Fireflies supported languages", help guide. https://guide.fireflies.ai/articles/2973706448-learn-about-fireflies-supported-languages | 11.12.2026 |
| 3 | Microsoft, "Supported languages for Microsoft Copilot". https://support.microsoft.com/en-us/microsoft-365-copilot/supported-languages-for-microsoft-365-copilot | *to open (Assanali)* |
| 4 | Microsoft, "Multilingual speech recognition in Microsoft Teams". https://support.microsoft.com/en-us/topic/650cb6d2-8a33-40e7-840d-36bb90216aa4 | 11.12.2026 |
| 5 | M. Bain et al., WhisperX, GitHub README. https://github.com/m-bain/whisperX (paper: LIT-11) | 11.12.2026 |
| 6 | Zackriya Solutions, Meetily, GitHub README (Community Edition, v0.4.x). https://github.com/Zackriya-Solutions/meetily | 11.12.2026 |
| 7 | rishikanthc (GitHub), Scriberr, GitHub README (v1.2.0). https://github.com/rishikanthc/Scriberr | 11.12.2026 |

Sources: the list of systems and criteria started from the 22.10 draft; Meetily and Scriberr were suggested by the supervisor in R1 (SR1-08).
