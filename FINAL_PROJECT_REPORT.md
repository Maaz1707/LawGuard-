# LawGuard: Final Project Report

## Abstract

LawGuard is an evidence-grounded, neuro-symbolic and uncertainty-aware research framework for Indian criminal-law decision support. It combines a genuinely trained multi-label IPC classifier, probability calibration, split-conformal uncertainty, official-source IPC–BNS correspondence, provenance retrieval, multi-valued statutory rules, allegation-span extraction, temporal transition handling, adaptive clarification and controlled human review. On the frozen 12,362-record LeSICiN test partition, the selected TF–IDF logistic model achieves 0.722109 micro F1 and 0.657805 macro F1. Platt calibration reduces Brier score from 0.045969 to 0.027772 and ECE from 0.096452 to 0.002995. These are IPC statistical results, not BNS performance or legal accuracy. No correspondence or statutory rule has qualified legal approval; the product makes that absence visible.

## 1. Introduction and problem statement

Legal complaint analysis is a high-stakes, information-incomplete task. A label classifier alone cannot establish whether statutory elements are present, which legal version applies, or whether an apparent correspondence is equivalent. Generative language fluency can obscure these gaps. LawGuard therefore treats classification as one input into a supervised evidence workflow rather than a legal decision.

The objectives were to build a reproducible genuine-data pipeline; preserve leakage boundaries; classify multiple IPC labels; quantify uncertainty; retrieve traceable statutory material; represent conditions explicitly; ask neutral clarification questions; protect personal data; and require qualified review before a BNS candidate becomes a reviewed recommendation.

## 2. Existing systems and research gap

LeSICiN provides a graph-aware legal statute identification research setting and the associated Zenodo record provides reproducible source data. Generic text classifiers address label prediction but not post-2024 correspondence validity, missing statutory conditions, temporal transition, privacy release gates or review provenance. Official NCRB/BPR&D correspondence is authoritative as correspondence evidence, but correspondence alone cannot prove complete legal equivalence. LawGuard's contribution is an engineering integration of these boundaries; it does not claim novelty priority or validated legal effectiveness.

## 3. Dataset engineering

The acquired source contains 66,074 valid cases: 42,835 train, 10,200 development and 13,039 test records with 100 IPC labels. Schema validation found no invalid source rows. Coverage and mapping feasibility selected 50 labels and retained 61,493 filtered records. Conflicting leakage groups removed 1,280 rows, leaving 60,213. Group-aware splitting produced 38,772 training, 4,538 validation, 4,541 calibration and 12,362 independent test records. The calibration partition was then divided, without leakage-group crossings, into 2,270 probability-calibration and 2,271 conformal-fitting records. Original IDs, labels, partitions and provenance remain preserved.

The pipeline performs Unicode normalisation, schema/label checks, invalid-row filtering, exact/near duplicate grouping, privacy detection, source tracking and explicit partial-mapping status. It never silently converts an IPC label into verified BNS ground truth.

## 4. Privacy methodology

Redaction uses deterministic high-precision patterns for Indian contact, identity, account, address and named-person contexts. A narrow 12-case synthetic fixture reported 9 TP, 0 FP and 0 FN, but this is not evidence of real-corpus anonymisation. An aggregate scan flagged 34,466 records for additional possible identifiers. Consequently, row-level publication is blocked and no sensitive samples appear in this report.

## 5. IPC–BNS correspondence and knowledge graph

The correspondence database contains 505 official pairs covering 500 IPC and 348 BNS sections. Selected labels map to 49 distinct BNS candidates. Relationships support one-to-one, one-to-many, many-to-one, modified and unmapped semantics with effective date, source rows, wording-change note and review status. The operational graph contains 849 nodes and 1,515 edges; every correspondence edge has provenance, and zero is legally validated.

## 6. System architecture and implementation

The frontend is a typed Next.js application. FastAPI exposes versioned authenticated APIs. SQLAlchemy provides SQLite local persistence and PostgreSQL-compatible models/migration. The inference registry supports the preserved scikit-learn backend and a disabled transformer adapter that refuses use without checkpoint-specific labels/calibration. NetworkX implements the current graph; BM25 and TF–IDF implement local hybrid retrieval. All core capabilities work without a paid LLM using deterministic evidence templates.

Authentication uses salted scrypt passwords and expiring signed bearer tokens. Server-side roles and ownership prevent cross-case access. Uploads are allow-listed and bounded. Audit data are redacted. Production configuration requires a secret and disables bootstrap by default.

## 7. Machine-learning methodology

The selected model is TF–IDF with one-vs-rest logistic regression and independent sigmoid outputs. ComplementNB provides a conventional comparison. Validation data select thresholds; test data never participate in fitting or model choice. The model predicts IPC labels only. An InLegalBERT-compatible PyTorch/Hugging Face workflow, with multi-label loss, imbalance handling, gradient accumulation, mixed precision, early stopping and checkpoint export, exists in executable Colab/Kaggle notebooks. This no-GPU host did not execute a responsible fine-tune, so no transformer result or checkpoint is reported.

## 8. Calibration, conformal prediction and selective decisions

Independent Platt calibrators fit on the probability-calibration subset. Label-conditional conformal thresholds fit on the disjoint conformal subset. At alpha 0.1, positive label-instance plausibility coverage is 0.901696 and negative coverage is 0.897912. Phase 3 additionally reports macro per-label ECE 0.007308, calibration strata, bootstrap intervals, case-level simultaneous coverage, prediction-set sizes and risk–coverage. Coverage is a statistical marginal property under exchangeability, not a legal guarantee.

The unified policy returns `CANDIDATE_FOR_REVIEW`, `REQUEST_CLARIFICATION`, `ABSTAIN` or `QUALIFIED_REVIEW_REQUIRED`. It considers language compatibility, missing information, uncertainty, source availability, mapping review and rule review.

## 9. Neuro-symbolic, temporal and clarification methods

Statutory rules represent facts and nested AND/OR/NOT operations. Evaluation returns supported by allegation, contradicted by available information, unknown, not applicable or requiring qualified interpretation, and retains narrative spans and sources. Draft rules cannot generate reviewed recommendations.

Temporal assessment uses alleged event dates around BNS commencement on 1 July 2024. Unknown dates, events on both sides of the transition and multiple events trigger qualified review; filing date alone never selects substantive law.

The clarification engine ranks gaps with a documented heuristic: conditions blocking review, temporal ambiguity, contradiction and uncertainty. It prevents repeat questions, persists responses and stops when gaps resolve or five rounds require escalation. It does not claim expected information gain because fitted response distributions are unavailable.

## 10. Multilingual, document and allegation processing

Language detection recognises English, Hindi, Marathi and Hinglish cues. Because the serving model is English-trained, incompatible inputs abstain; no multilingual accuracy is claimed. TXT, PDF, DOCX and images are parsed locally, with Tesseract OCR for scans. Original and transformed text remain separate. Audio is size/type validated but explicitly rejected when local speech transcription is unavailable.

The allegation extractor identifies mentioned entities, actions, dates, locations, relationships and event spans. Every result is labelled as an allegation rather than fact. Contradiction detection currently identifies differing dates associated with similar alleged actions and never decides truthfulness.

## 11. Experimental results and failure analysis

Logistic regression achieved micro/macro F1 of 0.722109/0.657805, precision 0.742530, recall 0.702781, exact match 0.250930 and hamming loss 0.037567. ComplementNB was substantially lower (about 0.4483/0.3693 micro/macro F1). Calibrated probability quality improved, but applying calibration is not an accuracy improvement claim. Long-tail per-label variation and low exact match demonstrate that the problem remains difficult.

There is no qualified benchmark ground truth, so retrieval, clarification and reasoning have engineering tests rather than legal-effectiveness scores. The 1,522 LawGuard-Bench candidates remain unreviewed. Unsupported language, missing event dates, absent reviewed rules and unverified mappings appropriately produce abstention, clarification or review escalation.

## 12. Security, ethics and limitations

LawGuard must not determine guilt, credibility or final legal outcomes. Judicial-text training creates domain shift relative to complaints. Correspondence may conceal changed elements or exceptions. Calibration can drift. Conformal assumptions can fail under distribution shift. Rule extraction is incomplete and unreviewed. Privacy redaction is not anonymisation. No independent security certification, legal validation, public deployment or privacy clearance exists.

## 13. Testing and deployment

Fifty-one Python tests and four Chromium Playwright journeys pass. The production frontend build passes with 22 generated pages. Actual screenshots show the live candidate/review boundary. The backend container image builds and Compose configuration validates, but full Compose runtime could not start on this limited rootless-VFS host due disk copying; native API/web startup is verified. The Compose design provides PostgreSQL, persistent volumes, health checks and secrets.

## 14. Conclusion and future scope

LawGuard demonstrates a functioning, honest alternative to an LLM wrapper: genuine trained inference is integrated with official-source retrieval, explicit uncertainty and human review. The next valid research steps are qualified mapping/rule/benchmark annotation, authorised privacy remediation, GPU transformer experiments, validated multilingual evaluation, stronger contradiction extraction, production security review and prospective user study. Claims should expand only when the corresponding evidence exists.

## Verified references

1. Law-AI, “LeSICiN,” official repository, https://github.com/Law-AI/LeSICiN (access/provenance recorded locally).
2. Zenodo record 6053791, https://zenodo.org/records/6053791.
3. Law-AI, “ILSiC,” https://github.com/Law-AI/ilsic.
4. Exploration Lab, “IL-TUR,” https://huggingface.co/datasets/Exploration-Lab/IL-TUR.
5. National Crime Records Bureau, Sankalan portal, https://www.ncrb.mha.gov.in/uploads/SankalanPortal/Index.html.
6. NCRB, IPC–BNS section table, https://www.ncrb.mha.gov.in/uploads/SankalanPortal/SectionTableBNS.html.
7. Bureau of Police Research and Development, *Comparison Summary BNS to IPC*, https://bprd.mha.gov.in/uploads/pdf/COMPARISON%20SUMMARY%20BNS%20to%20IPC%20.pdf.
