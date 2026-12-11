# Pre-Defense 1 Checkpoint

**Project:** *Local AI Meeting Assistant*

**Official topic:** *Development of a Local AI-Based System for Automated Transcription, Summarization, and Action-Item Extraction from Corporate Meetings*

**Repository:** [iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov)
**Assessment date:** 24 October 2026

> ### Correction — 11 December 2026 (tag)
>
> This note originally said that no tag had been created and that none should be created before the supervisor's final check. **That is no longer true.** After this note was written, a **lightweight** tag `prob-period-1` was pushed to the repository, pointing to commit [`73a9a0e`](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/commit/73a9a0e1a99b929d12e45e56dc7dcfa02e9db95c) ("Add files via upload", 24.10.2026 16:22; checked with `git ls-remote --tags` on 11.12.2026). It was created:
>
> - against the R2 verdict ("Not ready", accepted commit: none) and decision D-08;
> - against this note's own "Checkpoint tag restriction" (§E);
> - with the wrong name and type: the rules (Step 8, SR1-16) require an **annotated** tag `pre-defense-1` on the commit the supervisor accepts.
>
> `prob-period-1` is therefore **not** the checkpoint tag and does not mark an accepted commit. The team asks the supervisor whether it should be deleted. The annotated tag `pre-defense-1` will be created only after the supervisor confirms the accepted commit in §3.2 of the feedback record, and it will never be moved.
>
> Also since 24.10: commit `4dfb730` had replaced six documents (01, 04, 05, 06, 07, 09) with empty template files. Their content is being restored from `c81d54d` and revised for R1 in a separate PR; the statements below about empty documents describe the state on 24.10.

## A. Checkpoint Overview

This document records the repository state and verifiable project work for the first pre-defense checkpoint. It distinguishes completed documentation and planning from implementation, evaluation, and supervisor decisions that are not evidenced in the repository.

The project is at the **analysis, design, and planning stage**. Its intended outcome is a locally deployed assistant that transcribes corporate meetings, produces summaries, and extracts action items for human review. The 24 October checkpoint requires evidence of analysis, design, planning, and supervision; **a complete application is explicitly not required at this stage**. This assessment therefore evaluates the checkpoint deliverables, not product completion.

The assessment is based on the files available in this workspace, the recorded supervisor feedback, and the repository's accessible GitHub history and pull requests. The workspace copy has no `.git` directory, so its local branch and uncommitted-change status could not be verified.

## B. Completed Tasks

The statuses below describe only outcomes supported by repository contents or accessible GitHub history. “Partially complete” means that a document or plan exists but its stated objective is not yet evidenced as achieved.

| Task | Evidence of work | Related files / history | Status |
|---|---|---|---|
| Establish the project topic and initial documentation structure | The repository identifies the project, team tracks, supervisor, and intended documentation areas. The proposal and README retain numerous unfilled sections and placeholders. | [README](../../README.md), [project proposal](../01-proposal.md) | Partially complete |
| Prepare an initial literature review | A review with eight listed sources, thematic discussion, and references is present. The history includes a direct update to the literature and merged [GitHub PR #1](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/pull/1), which added a verification note. PR #1's actual diff did not itself add the listed source entries; completeness and source-by-source verification remain open. | [literature review](../03-literature-review.md), [commit 4dfb730](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/commit/4dfb730a329fa5aa69ba74c26767a8cf408b7053), [PR #1](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/pull/1) | Partially complete |
| Record a relevance-research plan | The repository states that no in-depth target-user interviews have yet been conducted, separates assumptions from verified findings, and provides an interview guide and consent materials. No interview record or verified interview finding is present. | [relevance status and plan](../02-relevance/README.md), [findings](../02-relevance/findings.md), [interview guide](../02-relevance/interview-guide.md), [consent template](../02-relevance/consent-template.md) | Partially complete |
| Document intended user scenarios and provide a prototype link | Five UX scenarios and a related use-case table are documented. The Figma link opens to a file titled “Untitled”; its preview thumbnail shows multiple UI frames. The remote `main` branch also contains the link in `docs/08-ux.md` and `prototype/08-ux.md` through a direct commit, not a PR. The interactive canvas did not render in this browser session, so the exact screens and journeys remain unverified. | [UX document](../08-ux.md), [remote prototype link note](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/blob/main/prototype/08-ux.md), [UX materials README](../08-ux/README.md), [prototype folder](../../prototype/) | Partially complete |
| Add an editable use-case diagram | A Mermaid use-case model is present and linked from the architecture document. GitHub [PR #2](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/pull/2) was merged and has a formal approval. This is one use-case diagram, not the complete set of required architecture diagrams. | [use-case source](../diagrams/src/usecase.mermaid), [architecture document](../07-architecture.md), [PR #2](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/pull/2) | Complete for the use-case source and link only |
| Record supervisor review and project risks/dependencies | The feedback document records R1, R2, D-08, and proposed carried-over tasks. A public YouTrack API check found seven LAM issues: LAM-1 is `Develop`, LAM-3/4/5 are `Backlog`, and LAM-2/6/7 are `Done`; assignee identities are anonymised. The `Done` statuses for LAM-6 and LAM-7 conflict with the current repository evidence: context/component diagrams are absent and the verification-plan tables remain blank. LAM-1 has no description. The project-management document's responsibility matrix and milestone evidence also remain incomplete. | [supervisor feedback](../11-supervisor-feedback.md), [project management and risks](../10-project-management.md), [YouTrack project](https://yerassyl.youtrack.cloud/projects/LAM) | Partially complete |
| Declare the use of AI tools | An AI-use declaration file exists. Its entries are general statements and do not verify individual authors' contribution or review of every artifact. | [AI_USAGE.md](../../AI_USAGE.md) | Partially complete |
| Confirm the seven D-08 PR deliverables | GitHub currently exposes two merged PRs (#1 and #2); both contain formal approvals. A later direct commit to `main` adds only the Figma link, not a D-08 PR. No PR #6 was found, and the accessible PR listing did not show the other D-08 deliverables. | [supervisor feedback, D-08](../11-supervisor-feedback.md), [GitHub pull requests](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/pulls), [direct prototype-link commit](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/commit/73a9a0e1a99b929d12e45e56dc7dcfa02e9db95c) | Not complete; see PR status below |

### D-08 PR status

The D-08 table in the supervisor feedback specifies seven required deliverables (including separate items for the context/component diagrams and the use-case diagram). In the accessible GitHub repository state, only these two PRs were found:

| GitHub PR | Verified content | State |
|---|---|---|
| [#1](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/pull/1) | Adds the literature-verification note to the literature review; the broader literature content is also present in a preceding direct commit. | Merged; formal approval recorded |
| [#2](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/pull/2) | Adds the Mermaid use-case source and links it from the architecture document. | Merged; formal approval recorded |

The D-08 submission-note PR (described there as PR 6) was not found; querying GitHub PR #6 returned not found. This is distinct from the two PRs that actually exist. On 24.10 the remote refs showed `main` and two feature branches, and no tag refs; a lightweight tag `prob-period-1` was added later (see the correction at the top). The supervisor's final-check table and accepted-commit confirmation in §3.2 of the feedback record are blank. Therefore, neither completion of all seven D-08 PR deliverables nor final supervisor approval is confirmed.

### Manual checks completed on 24 October 2026

- **Figma:** The Figma metadata endpoint and preview thumbnail were accessible. The file is titled “Untitled”; the thumbnail depicts multiple UI frames. The interactive prototype canvas rendered blank in this browser session, so access to the intended interactive flow and coverage of all five specified scenarios could not be confirmed. This is not evidence that the prototype is absent, but it is insufficient to verify it for committee use.
- **YouTrack:** An unauthenticated API query returned seven LAM issues. Current public states are LAM-1 `Develop`, LAM-2 `Done`, LAM-3 `Backlog`, LAM-4 `Backlog`, LAM-5 `Backlog`, LAM-6 `Done`, and LAM-7 `Done`. Assignees are displayed as anonymised accounts. LAM-1 has a null description. The descriptions of LAM-6 and LAM-7 mark criteria complete, but this conflicts with the inspected repository: LAM-6's promised context/component diagrams are absent, and [the verification plan](../09-verification-plan.md) remains an empty template. Tracker status must therefore not be treated as proof that those deliverables are present or tested.
- **Supervisor approval:** The accessible supervisor-feedback record still has a blank §3.2 final-check result and placeholder accepted commit/confirmation fields. It records the R2 verdict as “Not ready” and “Accepted commit ... none” on 23 October. No later approval was found; actual confirmation outside the repository is **Pending confirmation**.
- **GitHub rules and tags:** On 24.10 the GitHub tags endpoint returned an empty list (a lightweight tag `prob-period-1` was added later; see the correction at the top). The public branch-protection endpoint returned HTTP 401, so required-review and protection settings could not be verified without repository-admin access. No local or remote tag was created during this check.
- **Bibliography spot-check:** DOI landing pages confirmed the metadata for GATSum and the two sampled Kazakh-ASR articles. Crossref identifies the literature review's Zhabayev–Tukeyev reference as *Development of Technology for Summarization of Kazakh Text*, 2021, *International Journal of Advanced Computer Science and Applications*, vol. 12, no. 9, DOI [10.14569/ijacsa.2021.0120914](https://doi.org/10.14569/ijacsa.2021.0120914); that DOI is missing from the repository reference entry. Some publisher/Crossref requests were rate-limited or blocked, so this was a spot-check, not complete source-by-source validation.

## C. Project Deliverables

“Available” means that a file or link exists in the inspected repository. It does not mean that its content has been independently validated, approved, or completed.

| Category | Available artifacts and current state | Missing or incomplete elements |
|---|---|---|
| Project proposal and scope | [Project proposal](../01-proposal.md) contains the title and team/supervisor metadata. | Problem statement, target users, aim, measurable objectives, expected outcomes, scope, constraints, and engineering-complexity sections are mostly blank. The [README](../../README.md) also contains placeholders. |
| Evidence of relevance and user research | [Relevance README](../02-relevance/README.md), [interview guide](../02-relevance/interview-guide.md), [consent form](../02-relevance/consent-form.md), [consent template](../02-relevance/consent-template.md), and [findings table](../02-relevance/findings.md) exist. The README explicitly reports interviews as not yet conducted and provides a plan. | No interview records, observations, or verified user-research findings were found. Planned interviews are not evidence of completed research. |
| Literature review | [Literature review](../03-literature-review.md) contains eight numbered entries, a thematic review, and a reference list. GitHub PR #1 is merged. A limited DOI spot-check confirmed some records. | The review's scope and source count are not shown to satisfy the supervisor's ≥12-source target; the Zhabayev–Tukeyev entry omits its DOI (10.14569/ijacsa.2021.0120914). Publisher access/rate limits prevented full source-by-source verification. |
| Existing system comparison | [Existing systems document](../04-existing-systems.md) is present. | Selection, comparison criteria, comparison matrix, evidence, own tests, and gap analysis are empty. |
| Technology comparison | [Technology comparison](../05-technology-comparison.md) is present as a decision template. | No completed decision matrices, alternatives, evidence, or recorded decisions/ADRs are provided in that file. |
| Requirements specification | [Requirements document](../06-requirements.md) is present. | Functional and non-functional requirements are effectively blank; priorities, sources, measurable acceptance criteria, and verification methods are not recorded. |
| Architecture and diagrams | [Architecture document](../07-architecture.md), [diagram source instructions](../diagrams/src/README.md), and [Mermaid use-case source](../diagrams/src/usecase.mermaid) are present. PR #2 is merged. | No system-context or component diagram sources were found. The export folder contains only `.gitkeep`; the architecture text, consistency matrix, and requirements-to-components traceability are incomplete. |
| UX and prototype | [UX document](../08-ux.md) describes five scenarios and includes a Figma prototype URL. On remote `main`, [prototype/08-ux.md](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/blob/main/prototype/08-ux.md) repeats that link; its Figma thumbnail shows multiple UI frames. | The Figma file is titled “Untitled”; its interactive canvas rendered blank in this browser session. Exact screen content, whether all five scenarios are covered, and whether the committee can interact with it remain **Not verified**. No local screen exports were found in [docs/08-ux](../08-ux/) or the [prototype folder](../../prototype/). |
| Verification and evaluation plan | [Verification plan](../09-verification-plan.md) contains section headings for metrics, baselines, measurement conditions, and test levels. | The tables and procedures are blank. No test results, dataset plan, baselines, hardware measurements, or usability results were found. |
| Project management and risk management | [Project management document](../10-project-management.md) contains milestone headings, one risk, and a dependency list. A live public API check found seven LAM tasks with three `Done`, three `Backlog`, and one `Develop`; assignee identities are anonymised. | Responsibility matrix is blank; milestone evidence is incomplete. LAM-6 and LAM-7 are marked `Done` in YouTrack despite missing/incomplete corresponding repository deliverables; LAM-1 has no description. Public access does not establish whether the full task ownership and review rules are satisfied. |
| Supervisor feedback | [Supervisor feedback record](../11-supervisor-feedback.md) contains R1/R2 findings, decisions, D-08 deliverables, carried-over actions, and a consultation log. | Its final-check section, team-response fields, accepted commit, and confirmation for the checkpoint tag remain unfilled in the accessible record. R2 says “Not ready”; a subsequent supervisor approval was not found. A blank template/log entry does not evidence a meeting or approval. |

## D. Known Limitations

### Confirmed limitations

1. **Application implementation has not started in the inspected workspace.** `src/` contains only `.gitkeep`; no runnable application modules or automated test files were found. This is consistent with the stated analysis/design/planning stage and is **not a missing 24 October checkpoint deliverable**. The README says setup/run/test instructions will be added when runnable code exists.
2. **Most core documents remain templates or partial drafts.** The proposal, existing-system comparison, technology comparison, requirements, architecture description, and verification plan contain blank sections or matrices.
3. **User research is planned, not completed.** The relevance README says that no in-depth interviews have been conducted; the findings table and interview-record directory contain no completed interview results.
4. **The architecture work is incomplete.** One editable use-case diagram exists; system-context and component diagrams and readable diagram exports were not found.
5. **Prototype readiness is only partially established.** The Figma URL opens to metadata and a thumbnail showing several UI frames, but the interactive canvas rendered blank in this browser session. The five required scenarios and interactive behavior are therefore not verified. The remote `main` branch has a two-line [link note](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/blob/main/prototype/08-ux.md); the local workspace copy does not include that file, and no local exports were found.
6. **Testing and AI-quality evaluation are not evidenced.** The verification plan has no completed metrics or procedures, and the inspected workspace contains no tests, evaluation scripts, or measured results.
7. **Technical feasibility remains unverified.** The supervisor feedback identifies the hardware inventory and model feasibility spike as outstanding; no hardware table or spike results were found in the inspected files. No integrated ASR, diarization, summarization, or action-item extraction components were found.
8. **The seven D-08 PR deliverables and final supervisor confirmation are not complete or not verifiable.** Only PRs #1 and #2 were found merged. A direct commit adds a Figma URL but does not replace the missing required PRs. The final-check record is blank, and the public branch-protection endpoint requires authentication. On 24.10 the tags endpoint returned no tags; a lightweight tag `prob-period-1` was created afterwards without supervisor confirmation (see the correction at the top).
9. **Local Git state is unavailable in this workspace.** The workspace has no `.git` directory, so a local branch, local changes, and correspondence between the workspace copy and a particular commit could not be confirmed. The remote history, PRs, and refs were checked separately.

### Potential risks requiring verification

- The Figma preview thumbnail is publicly accessible in this check, but the interactive player rendered blank. Verify it in a standard committee/browser session and click through each of the five documented UX flows.
- Model performance, local resource requirements, licensing/access conditions, and zero-egress behavior remain risks until measured and tested. No such tests are evidenced here.
- YouTrack currently marks LAM-6 and LAM-7 `Done`, but their described deliverables are not fully present in the repository. The task descriptions, ownership, and completion claims should be reconciled with the actual files and evidence.
- The branch-protection settings could not be inspected without authenticated repository-admin access; the HTTP 401 response is not proof that protection is absent.
- Several bibliography entries were spot-checked, but publisher access/rate limits prevented full source-by-source validation. Add the confirmed DOI to the Zhabayev–Tukeyev entry and complete the remaining checks before academic submission.

## E. Remaining Tasks

Priorities are checkpoint-oriented. No new owners or deadlines are assigned here; any ownership or dates previously proposed by the supervisor remain subject to confirmation.

| Required action | Priority | Dependencies | Related files / components |
|---|---|---|---|
| Complete the remaining D-08 deliverables through reviewed PRs and verify their merge state; the checkpoint note itself is still unmerged in the repository history available for this assessment. | High | Required before final checkpoint review; follow the D-08 review and authorship rules. | [D-08 plan](../11-supervisor-feedback.md), all deliverables listed in §3.1 |
| Complete and record the supervisor's final check, including accepted commit and decision. | High | D-08 PR review and links must be available to the supervisor. | [Final-check record](../11-supervisor-feedback.md#32-final-check-before-the-tag--24-october-2026-to-be-completed-by-the-supervisor) |
| Obtain explicit supervisor confirmation and verify that all seven required PR deliverables have been merged before creating any checkpoint tag. | High | All seven required PRs merged and final supervisor confirmation recorded. | [D-08 and §3.2](../11-supervisor-feedback.md) |
| Complete the proposal and make its scope, objectives, expected outcomes, user roles, and constraints consistent with requirements and architecture. | High | Relevance evidence and requirement priorities should inform the proposal. | [Proposal](../01-proposal.md), [requirements](../06-requirements.md) |
| Conduct and document consented target-user interviews or observations; distinguish evidence from assumptions and connect findings to requirements. | High | Approved interview/consent process; respondents and consent arrangements. | [Relevance materials](../02-relevance/README.md), [interview guide](../02-relevance/interview-guide.md), [findings](../02-relevance/findings.md) |
| Complete requirements with priorities, sources, measurable acceptance criteria, and verification methods. | High | Proposal scope and relevance evidence. | [Requirements](../06-requirements.md) |
| Complete the system-context and component diagrams, add readable exports, and establish traceability from requirements to architecture and tests. | High | Stable requirements and architecture decisions. | [Architecture](../07-architecture.md), [diagram sources](../diagrams/src/), [diagram exports](../diagrams/export/) |
| Verify the external prototype link and provide the required screen assets; conduct and record walkthroughs when participants are available. | High | User scenarios and requirements; participant availability for walkthroughs. | [UX document](../08-ux.md), [UX materials](../08-ux/), [prototype](../../prototype/) |
| Reconcile YouTrack `Done` statuses for LAM-2, LAM-6, and LAM-7 with the actual repository deliverables; fill the null LAM-1 description and confirm assignees through an authorized project view. | High | Access to the project tracker and responsible team members. | [YouTrack project](https://yerassyl.youtrack.cloud/projects/LAM), [architecture](../07-architecture.md), [verification plan](../09-verification-plan.md), [literature review](../03-literature-review.md) |
| Verify branch protection while authenticated as an authorized repository administrator, and record whether the required pull-request review rules are enabled. | Medium | Repository-admin access. | [GitHub repository settings](https://github.com/iloveeroha/Diploma-Project-by-Jetibay-Sherkenov-Yessenbekov/settings/branches) |
| Complete source-by-source bibliography validation and add the identified Zhabayev–Tukeyev DOI. | Medium | Access to the cited publisher/source records. | [Literature review](../03-literature-review.md) |
| Complete system comparisons, technology decision records, and the evaluation plan with evidence, baselines, datasets, measurement conditions, and procedures. | Medium | Requirements, source verification, and hardware/data availability. | [Existing systems](../04-existing-systems.md), [technology comparison](../05-technology-comparison.md), [ADRs](../adr/), [verification plan](../09-verification-plan.md) |
| Record hardware inventory and run documented, consent-compliant feasibility tests for the proposed local AI components. | Medium | Available hardware, model access/licence conditions, and consented audio. | [Project risks/dependencies](../10-project-management.md), planned evaluation materials |
| After the documentation and design baselines are stable, implement the application and add automated and end-to-end tests; then measure system and AI quality against the completed evaluation plan. | Medium | Requirements, architecture, prototype, and evaluation criteria. | `src/`, tests and evaluation assets (none found in the inspected workspace) |
| Complete README setup/status links and project-management records, including responsibility and task tracking evidence. | Medium | Verified repository/project-tracker links and agreed responsibilities. | [README](../../README.md), [project management](../10-project-management.md) |

### Checkpoint tag restriction

**Correction (11.12.2026):** contrary to this restriction, a lightweight tag `prob-period-1` was created; it is not the checkpoint tag (see the top of this note).

**The `pre-defense-1` tag is not created or moved by this checkpoint task. It may be created only after both conditions are met: (1) all seven mandatory D-08 PR deliverables have been merged, and (2) the supervisor has confirmed the accepted commit under §3.2 of the supervisor-feedback record. Writing this document does not satisfy either condition and is not sufficient grounds for creating the tag.**

## F. Readiness Assessment

| Readiness area | Assessment |
|---|---|
| Documentation | **Partial.** A broad document structure and several planning materials exist, but core proposal, requirements, comparisons, architecture description, and verification content remain incomplete. |
| Architecture and design | **Early / partial.** One use-case model is available; the required context and component views, traceability, and decision records are absent or incomplete. |
| Prototype | **Partial; interactivity not verified.** The public thumbnail shows multiple UI frames, but the interactive canvas rendered blank. The five scenarios, working prototype flow, and committee access remain unconfirmed; no local screen exports were found. |
| Software implementation | **Not required at this checkpoint.** No runnable product modules were found in `src/`, consistent with the requirement that a complete application is not required before the implementation stage. |
| Testing and evaluation | **Not ready.** The plan is a skeleton, with no recorded test execution or measured quality/performance results. |

The written R2 verdict in the supervisor-feedback record is **Not ready**, based on the checkpoint evidence available at that review. The accessible final-check fields remain blank; any subsequent supervisor decision is **Pending confirmation**. The public project tracker currently marks some documentation deliverables `Done` that are not complete in the inspected repository, so those task states do not change this assessment. The lack of a complete product is not a reason for this checkpoint verdict: the stated 24 October requirements explicitly say that an application is not required at this stage. Readiness remains limited by incomplete required analysis, architecture, prototype verification, and evaluation-planning materials.

## G. Final Summary

The repository contains an initial project document set, a relevance-research plan, literature-review material, UX scenarios, a Mermaid use-case diagram, project-risk/dependency notes, and a supervisor-feedback record. GitHub history confirms two merged PRs: the literature-review verification note and the use-case diagram/documentation link. Manual checks also found a Figma preview thumbnail and seven public YouTrack tasks, but the interactive prototype remains unverified and some tracker statuses conflict with repository files.

The principal checkpoint limitations are incomplete required documentation and architecture, no completed user interviews, an interactive prototype that could not be verified, and an unfinished evaluation plan. A complete application is not required at this stage. The highest-priority actions are to reconcile tracker statuses with evidence, complete and review the remaining D-08 deliverables, obtain and record the supervisor's final decision, and finish the requirements, architecture, research evidence, and prototype verification needed for the checkpoint. The checkpoint tag remains prohibited until all seven mandatory PRs are merged and supervisor confirmation is recorded.
