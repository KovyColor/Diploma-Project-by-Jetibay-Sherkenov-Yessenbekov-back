# Literature review

## 1. Search protocol

| Item | Value |
|---|---|
| Databases | Crossref, publisher pages, ACL Anthology, AITU Scientific Journal, GitHub |
| Keywords | meeting summarisation, abstractive summarization, multilingual ASR, Kazakh speech recognition, action-item extraction, diarisation |
| Years | 2021–2026, with software repositories and foundational works allowed |
| Inclusion criteria | Traceable publication or maintained open-source repository; relevance to meeting summarisation, Kazakh/Russian ASR, diarisation or local deployment |
| Exclusion criteria | Untraceable metadata, unrelated summarisation tasks, or claims that cannot be checked against the source |

The review distinguishes scientific publications from software documentation. DOI metadata and access dates are listed in the References section and in [`references.bib`](references.bib).

**Search log.**

| Date | Database / source | Query or action | Result |
|---|---|---|---|
| 10.10.2026 | Supervisor list G-04 | Verified list of 10 publications | LIT-01 … LIT-05 taken from it |
| 22–24.10.2026 | Crossref, publisher pages | Checked every entry of the 22.10 draft; removed untraceable rows 3, 4, 5, 7 (SR1-07) | 8 entries kept or corrected |
| 11.12.2026 | Crossref API, ACL Anthology, ISCA Archive, PMLR, DOAJ | "Kazakh speech recognition", "Turkic multilingual ASR", "speaker diarization pyannote", "WhisperX", "AMI meeting corpus", "LLM summarization benchmark" | LIT-09 … LIT-15 added; DOI of LIT-06 added |

**Count.** 15 sources, of which 14 are scientific publications (journal, conference or workshop papers) and 1 is a software repository (LIT-07). Kazakh-specific sources: LIT-03, LIT-04, LIT-05, LIT-06, LIT-12, LIT-13. Path to ≥ 20 references with ≤ 30 % internet sources for the final report (ДП-AITU-19 п. 28): add sources on code-switched ASR, action-item extraction from meetings and LLM hallucination detection during the evaluation phase.

> **Every author must open and read each source before the review** (SR1-07, ДП-AITU-01 §53). LIT-09 … LIT-15 were found and their metadata checked with an AI assistant (declared in `AI_USAGE.md`); the summaries in the table are based on the abstracts and must be confirmed by Zhanassyl against the full texts.

## 2. Analysis table

| ID | Reference | Year | Type | Problem | Method / contribution | Data / languages | Relevance and limitation |
|---|---|---:|---|---|---|---|---|
| LIT-01 | Jiang, Zou, Xu & Zhang, “GATSum: Graph-Based Topic-Aware Abstract Text Summarization” | 2022 | Journal article | Long-document topic structure | Graph-based topic-aware abstractive summarisation | General text; language depends on corpus | Supports modelling topic transitions; not a meeting-specific or Kazakh evaluation |
| LIT-02 | Rennard, Shang, Hunter & Vazirgiannis, “Abstractive Meeting Summarization: A Survey” | 2023 | Survey | Fragmented meeting-summarisation research | Reviews datasets, evaluation and modelling approaches | Meeting data, primarily English | Frames the evaluation plan; does not solve local multilingual deployment |
| LIT-03 | Karabaliyev & Kolesnikova, “Kazakh Speech and Recognition Methods: Error Analysis and Improvement Prospects” | 2024 | Journal article | Recognition errors for Kazakh speech | Error analysis and improvement directions | Kazakh | Motivates language-specific error reporting; does not provide our product workflow |
| LIT-04 | Makhataeva, Atymtay, Meiramov et al., “Multilingual Automatic Speech Recognition Interface for Typing” | 2025 | Journal article | Usability and performance across languages | Multilingual ASR interface evaluation | Kazakh, Russian and English | Supports bilingual UX requirements; typing-interface results are not meeting diarisation results |
| LIT-05 | Aben, Kazbekova, Ismagulova & Ibrayeva, “Audio-to-Text Translation for the Hard of Hearing” | 2025 | Journal article | Accessible audio-to-text conversion | Whisper model-based study | Audio-to-text; language scope reported by source | Supports Whisper as a candidate; accuracy and meeting-domain transfer require local evaluation |
| LIT-06 | Zhabayev & Tukeyev, “Development of Technology for Summarization of Kazakh Text” | 2021 | Journal article | Kazakh text summarisation | Technology for abstractive/extractive Kazakh summarisation | Kazakh text | Establishes Kazakh summarisation context; meeting transcripts remain a harder domain |
| LIT-07 | OpenNMT, “CTranslate2” | — | Open-source software repository | Efficient local neural inference | CTranslate2 software engine for transformer models | Local deployment; model-dependent languages | Supports resource-efficient inference; repository documentation is not a peer-reviewed study |
| LIT-08 | Adams et al., “From Sparse to Dense: GPT-4 Summarization with Chain of Density Prompting” | 2023 | Workshop paper | Preserving salient entities while increasing summary density | Chain-of-Density prompting | English news summarisation setting | Provides a prompt-design idea; it must be tested rather than assumed to work for bilingual meetings |
| LIT-09 | Radford, Kim, Xu, Brockman, McLeavey & Sutskever, “Robust Speech Recognition via Large-Scale Weak Supervision” (Whisper) | 2023 | Conference paper (ICML) | Speech recognition that works across domains without fine-tuning | Encoder–decoder transformer trained on 680 000 hours of weakly supervised multilingual and multitask audio–transcript pairs | Multilingual, incl. Russian and Kazakh in the training mix | Basis of all ASR candidates (faster-whisper, WhisperX). Reported quality is on public benchmarks; low-resource languages such as Kazakh need our own measurement (EVAL-01) |
| LIT-10 | Bredin, “pyannote.audio 2.1 speaker diarization pipeline: principle, benchmark, and recipe” | 2023 | Conference paper (Interspeech) | Reproducible speaker diarization | Segmentation model + speaker embeddings + clustering, with a benchmark across datasets and a recipe for adaptation | Several public diarization corpora (mostly English) | Explains the pipeline behind our diarization stage; we use the newer pyannote.audio 4.x `community-1` model (D-07), so DER must be re-measured (EVAL-02) |
| LIT-11 | Bain, Huh, Han & Zisserman, “WhisperX: Time-Accurate Speech Transcription of Long-Form Audio” | 2023 | Conference paper (Interspeech) | Whisper gives inaccurate timestamps and drifts on long audio | VAD-based segmentation and batched transcription, then forced phoneme alignment for word timestamps | Long-form English benchmarks | Word timestamps are needed for quote playback (FR-11); WhisperX is our baseline B0. Its forced alignment needs a phoneme model per language, which is not listed for Kazakh |
| LIT-12 | Mussakhojayeva, Dauletbek, Yeshpanov & Varol, “Multilingual Speech Recognition for Turkic Languages” | 2023 | Journal article (Information, MDPI) | Low-resource Turkic ASR | 13 monolingual and 9 multilingual end-to-end models; pooled training data | 10 Turkic languages incl. Kazakh; also English and Russian as unrelated languages | Multilingual training with related languages lowered WER by ≈54 % on average vs. monolingual models. Supports evaluating multilingual models for Kazakh; read speech, not meetings |
| LIT-13 | Khassanov, Mussakhojayeva, Mirzakhmetov, Adiyev, Nurpeiissov & Varol, “A Crowdsourced Open-Source Kazakh Speech Corpus and Initial Speech Recognition Baseline” | 2021 | Conference paper (EACL) | Lack of open Kazakh speech data | Crowdsourced corpus (KSC) and baseline ASR models | Kazakh | Candidate test set for a Kazakh sanity check (09 §3.2); licence to be checked; read speech, so not representative of meetings |
| LIT-14 | Carletta et al., “The AMI Meeting Corpus: A Pre-announcement” | 2006 | Conference paper (MLMI 2005, LNCS 3869) | Need for annotated multi-party meeting data | Recorded and annotated meetings with transcripts, speaker turns and summaries | English | Standard data for meeting ASR, diarization and summarisation; used for English DER comparison. Not usable for Kazakh/Russian (SR1-13c) |
| LIT-15 | Zhang, Ladhak, Durmus, Liang, McKeown & Hashimoto, “Benchmarking Large Language Models for News Summarization” | 2024 | Journal article (TACL) | How good LLM summaries are and how to evaluate them | Human evaluation of ten LLMs; comparison with freelance-written reference summaries | English news | Instruction tuning matters more than model size; low-quality references distort overlap metrics. Justifies human rating as the primary summary metric (EVAL-04). News, not meetings |

## 3. Critical review by theme

### Meeting summarisation

Meeting summaries must preserve decisions, speakers and commitments rather than only compressing topical content. The survey in LIT-02 provides the broad evaluation context, while LIT-01 motivates explicit topic structure. The project therefore evaluates summaries together with action-item fields and supporting quotes, not only generic text overlap.

### Kazakh and multilingual ASR

LIT-03 identifies language-specific recognition errors, and LIT-04 evaluates a Kazakh/Russian/English interface. LIT-05 provides evidence for a Whisper-based direction. These sources support recording language metadata and reporting separate Kazakh, Russian and mixed-language results. They do not justify assuming equal performance across languages.

### Speech recognition, timestamps and diarization

Whisper (LIT-09) is the common base of the ASR candidates; it was trained on weakly supervised multilingual web data, so quality for Kazakh cannot be taken from its English benchmarks. WhisperX (LIT-11) adds VAD-based segmentation and forced alignment to get accurate word timestamps, which our quote playback needs; it is also our baseline B0. pyannote (LIT-10) describes the diarization pipeline we build on. Kazakh-specific work (LIT-12, LIT-13) shows that multilingual training with related Turkic languages helps, but it evaluates read and crowdsourced speech. The AMI corpus (LIT-14) is the standard meeting benchmark but only English. Together these sources justify our own consented kk/ru/mixed gold set.

### Kazakh summarisation and local inference

LIT-06 provides a Kazakh summarisation baseline. CTranslate2 provides an engineering route for local inference, while its repository status means it must not be cited as a scientific result. Prompting ideas from LIT-08 are treated as an experiment, with human verification required for names, deadlines and ownership.

## 4. Limitations the project takes into account

| Limitation | Source IDs | Project response |
|---|---|---|
| Topic structure and long context can be lost | LIT-01, LIT-02 | Use staged processing and verify summaries against transcript segments |
| Kazakh and mixed-language ASR errors are not uniform | LIT-03, LIT-04, LIT-05 | Report results by language and preserve editable transcript text |
| Kazakh meeting summarisation evidence is limited | LIT-06 | Treat the Kazakh summariser as an evaluated candidate, not a guaranteed baseline |
| Prompting does not replace factual verification | LIT-08 | Require action-item review and audio-quote seeking before export |
| ASR timestamps and diarization are needed together for evidence playback | LIT-10, LIT-11 | Align words to speaker turns and keep word timestamps for quote playback (FR-06, FR-11) |
| Published Kazakh results are on read speech, English meeting data dominates | LIT-12, LIT-13, LIT-14 | Record a consented kk/ru/mixed gold set; use public corpora only as a sanity check (09 §3.2) |
| Overlap metrics are unreliable for LLM summaries | LIT-15 | Human rating as the primary summary metric, ROUGE-L only secondary (EVAL-04) |
| Inference engines have different licensing and performance constraints | LIT-07, LIT-09 | Record model and engine versions and test local resource usage |

## References

1. M. Jiang, Y. Zou, J. Xu, and M. Zhang, “GATSum: Graph-Based Topic-Aware Abstract Text Summarization,” *Information Technology and Control*, vol. 51, no. 2, 2022. DOI: [10.5755/j01.itc.51.2.30796](https://doi.org/10.5755/j01.itc.51.2.30796). Accessed: October 2026.
2. V. Rennard, G. Shang, J. Hunter, and M. Vazirgiannis, “Abstractive Meeting Summarization: A Survey,” *Transactions of the Association for Computational Linguistics*, vol. 11, 2023. DOI: [10.1162/tacl_a_00578](https://doi.org/10.1162/tacl_a_00578). Accessed: October 2026.
3. Y. Karabaliyev and K. Kolesnikova, “Kazakh Speech and Recognition Methods: Error Analysis and Improvement Prospects,” *Scientific Journal of Astana IT University*, vol. 20, 2024. DOI: [10.37943/20DZGH8448](https://doi.org/10.37943/20DZGH8448). Accessed: October 2026.
4. Zh. Makhataeva, N. Atymtay, R. Meiramov et al., “Multilingual Automatic Speech Recognition Interface for Typing: Usability Study and Performance Evaluation for Kazakh, Russian, and English,” *Scientific Journal of Astana IT University*, vol. 24, 2025. DOI: [10.37943/24AHNP6638](https://doi.org/10.37943/24AHNP6638). Accessed: October 2026.
5. A. Aben, G. Kazbekova, Zh. Ismagulova, and G. Ibrayeva, “Audio-to-Text Translation for the Hard of Hearing: A Whisper Model-Based Study,” *Scientific Journal of Astana IT University*, vol. 22, 2025. DOI: [10.37943/22SNOK5872](https://doi.org/10.37943/22SNOK5872). Accessed: October 2026.
6. T. Zhabayev and U. Tukeyev, “Development of Technology for Summarization of Kazakh Text,” *International Journal of Advanced Computer Science and Applications*, vol. 12, no. 9, 2021. DOI: [10.14569/IJACSA.2021.0120914](https://doi.org/10.14569/IJACSA.2021.0120914). Accessed: 11 December 2026.
7. OpenNMT, “CTranslate2,” open-source software repository, 2026. Available: [https://github.com/OpenNMT/CTranslate2](https://github.com/OpenNMT/CTranslate2). Accessed: October 2026.
8. G. Adams et al., “From Sparse to Dense: GPT-4 Summarization with Chain of Density Prompting,” *NewSum Workshop*, 2023. DOI: [10.18653/v1/2023.newsum-1.7](https://doi.org/10.18653/v1/2023.newsum-1.7). Accessed: October 2026.
9. A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey, and I. Sutskever, “Robust Speech Recognition via Large-Scale Weak Supervision,” in *Proc. 40th Int. Conf. on Machine Learning (ICML)*, PMLR vol. 202, 2023, pp. 28492–28518. Available: [https://proceedings.mlr.press/v202/radford23a.html](https://proceedings.mlr.press/v202/radford23a.html). Accessed: 11 December 2026.
10. H. Bredin, “pyannote.audio 2.1 speaker diarization pipeline: principle, benchmark, and recipe,” in *Proc. Interspeech 2023*, pp. 1983–1987. DOI: [10.21437/Interspeech.2023-105](https://doi.org/10.21437/Interspeech.2023-105). Accessed: 11 December 2026.
11. M. Bain, J. Huh, T. Han, and A. Zisserman, “WhisperX: Time-Accurate Speech Transcription of Long-Form Audio,” in *Proc. Interspeech 2023*, pp. 4489–4493. DOI: [10.21437/Interspeech.2023-78](https://doi.org/10.21437/Interspeech.2023-78). Accessed: 11 December 2026.
12. S. Mussakhojayeva, K. Dauletbek, R. Yeshpanov, and H. A. Varol, “Multilingual Speech Recognition for Turkic Languages,” *Information*, vol. 14, no. 2, p. 74, 2023. DOI: [10.3390/info14020074](https://doi.org/10.3390/info14020074). Accessed: 11 December 2026.
13. Y. Khassanov, S. Mussakhojayeva, A. Mirzakhmetov, A. Adiyev, M. Nurpeiissov, and H. A. Varol, “A Crowdsourced Open-Source Kazakh Speech Corpus and Initial Speech Recognition Baseline,” in *Proc. 16th Conf. of the European Chapter of the ACL (EACL)*, 2021, pp. 697–706. DOI: [10.18653/v1/2021.eacl-main.58](https://doi.org/10.18653/v1/2021.eacl-main.58). Accessed: 11 December 2026.
14. J. Carletta et al., “The AMI Meeting Corpus: A Pre-announcement,” in *Machine Learning for Multimodal Interaction (MLMI 2005)*, LNCS vol. 3869, Springer, 2006. DOI: [10.1007/11677482_3](https://doi.org/10.1007/11677482_3). Accessed: 11 December 2026.
15. T. Zhang, F. Ladhak, E. Durmus, P. Liang, K. McKeown, and T. B. Hashimoto, “Benchmarking Large Language Models for News Summarization,” *Transactions of the Association for Computational Linguistics*, vol. 12, pp. 39–57, 2024. DOI: [10.1162/tacl_a_00632](https://doi.org/10.1162/tacl_a_00632). Accessed: 11 December 2026.

<!-- Verified by Track C (Zhanassyl Sherkenov) against supervisor guidance G-04: DOIs confirmed. -->
