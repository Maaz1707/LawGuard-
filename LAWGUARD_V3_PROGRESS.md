# LawGuard 3.0 Phase 1 — Legal knowledge engine

## Completed
- 575 IPC identifiers in the acquired AP High Court arrangement: 511 base section numbers plus inserted identifiers. No missing arranged identifiers; 21 omitted/repealed markers retained. This is a historical consolidation snapshot with uncertified as-of date, not a certification of current law.
- All 358 enacted BNS sections extracted from the official Gazette; NCRB arrangement supplies independently traceable titles/chapter references. No missing arranged identifiers. Secondary older UP Police IPC snapshot has 567 identifiers, retained separately.
- Detected numeric subsection identifiers (unique within each section): IPC 67, BNS 312. Literal component occurrences: IPC 70, BNS 313. These mechanical counts and excerpt boundaries are not certified semantic decomposition.
- Definitions, exception provisions, explanation/illustration markers, punishment/condition excerpts and cross-reference mentions retain source spans, official URLs, PDF pages, source/text hashes and snapshot versions. PDF editorial notes/marginal titles may remain; no legally certified transcription is claimed.
- Original 505 correspondence pairs unchanged; all 505 now resolve to both source texts. 42 one-sided official table rows retained separately (10 source-declared new, 19 deleted/repeal-marked, 13 unclassified). No equivalence inferred and zero qualified approvals.
- Independent 933-document IPC/BNS BM25 + TF–IDF search, graph provenance/components, explicit section navigation, date warnings and source-backed lexical reading assistance integrated. ML predictions remain separate and are not reordered or unioned with search candidates.
- Existing explorer exposes source text, structure and older IPC snapshot. Analysis exposes separate statutory references, allegation spans, unknowns, exception excerpts, clarification and source citations. Downloaded assessment distinguishes independent references.

## Verification and resources
- Production model, calibration and frozen split SHA-256 unchanged: `reports/statutes_v3_baseline_preservation.json`.
- Targeted suite: 24 passed. Final regression: 60 passed (2 dependency deprecation warnings), `reports/statutes_v3_tests.log`. Production build and final browser evidence are recorded below.
- Chromium verified guest access, independent BNS search, temporal warning, full source expansion, older snapshot, genuine model analysis and download. Explorer widths: 320/390/768/1366 pixels without document overflow; zero page errors or failed requests.
- Search index load 1.23 seconds; median five-query search latency 7.13 ms, maximum 48.65 ms; measured process RSS 198,004,736 bytes. Engineering measurements, not legal or retrieval accuracy.
- Graph: 1,509 nodes, 4,376 edges, 505 correspondence edges; zero missing correspondence provenance and zero legally validated edges.

## Reproduction and recoverable files
```bash
python scripts/build_statutory_corpus.py --download
python scripts/export_statutory_artifacts.py
python scripts/start_local.py
```
Full text/PDF artefacts remain local-only: `knowledge/statutes/official/` and `knowledge/statutes/derived/v3/`. Export: `/workspace/LawGuard-V3-Statutory-Knowledge.zip` (checksum manifest included). Do not commit these local copies without a redistribution review. Source catalogue: `configs/statutory_sources.json`. Aggregate coverage/provenance: `reports/statutes_v3_manifest.json`; legislative audit: `reports/statutes_v3_legislative_audit.json`; performance: `reports/statutes_v3_performance.json`.

## Genuine limitations
India Code direct PDFs and act page returned HTTP 503; MHA candidate page redirected to its home page. Acquired S.O. 850(E), 23 February 2024 excludes BNS 106(2) from 1 July 2024 commencement. Subsequent commencement/amendments, state variations and judicial effects remain unverified. Review is required before reliance, including on historical IPC provisions whose judicial effect may differ from printed text. Full source-span coverage does not establish current legislative completeness, complete offence-condition formalisation, legal applicability, or classification accuracy. No legal approvals, citizen-domain accuracy, new model training or BNS classification performance claimed.

Evidence: `reports/statutes_v3_browser.json`, `reports/statutes_v3_export.json`. Legislative endpoint checks additionally reached the MHA Acts/Policies page without locating a verified later commencement notification; the newer NCRB host was unavailable. No absence-of-amendment inference is made.

## Final release verification
60 Python tests passed; production Next.js build passed (23 pages). Final Chromium journey passed with zero page errors/failed requests and matching viewport/document widths at 320, 390, 768 and 1366 pixels. The generated summary contains a separate independent-statutory-references section. Actual synthetic-case browser analysis took 1,449 ms (one observation, not a latency guarantee). Live corpus SHA-256 matches the exported manifest. Frontend/backend remain running through the local launcher. Source-only CI includes statutory parser/integrity tests; full official corpus tests require local artefacts.

Semantic experiment checkpoint: `masked_sgd_full`; `artifacts/v3_semantic_001/results.json`, aggregate `reports/semantic_v3_results.json`. Production not modified.

Semantic runtime diagnostic: ONNX Runtime 1.32.0 initially executed a single embedding, then reproducibly segfaulted while importing its native extension, including in a fresh isolated process. No full embeddings or performance results claimed from the crashed process. Testing a stable CPU wheel; sparse model checkpoint preserved.

Semantic experiment checkpoint: `embedding_resource_pilot`; `artifacts/v3_semantic_002/results.json`, aggregate `reports/semantic_v3_results.json`. Production not modified.

Semantic experiment checkpoint: `embedding_performance_pilot`; `artifacts/v3_semantic_002/results.json`, aggregate `reports/semantic_v3_results.json`. Production not modified.

Semantic experiment checkpoint: `embedding_stopped_performance_gate`; `artifacts/v3_semantic_002/results.json`, aggregate `reports/semantic_v3_results.json`. Production not modified.

# Phase 2 — Semantic intelligence: executed outcome
Preserved `b4076a4`, serving configuration, production model/calibration and original split hashes. No test-set model selection or private uploads. Four genuine experimental classifiers were fitted: one full-text masked SGD and three matched pilot classifiers. No neural fine-tuning or production promotion.
## Full-text section-masked baseline
38,772 training / 4,538 development records, 50 original IPC labels. Word TF–IDF (1–2 grams, 40k features), balanced log-loss SGD, alpha 1e-5, max_iter 50, seed 42. Explicit references (including non-target section references) masked; judgment-outcome vocabulary retained. Historical 0.5430 is reported evidence: its exact source/hyperparameters were never pushed and cannot be exactly reproduced.
Full-development threshold-tuned Micro/Macro F1: 0.536852 / 0.477989. Group-heldout development Micro/Macro F1: 0.526024 / 0.464123. Threshold-tune/holdout counts: 2,271 / 2,267; leakage groups disjoint. Full-dev tuned scores are optimistic resubstitution and are kept separate from heldout measurements. Prior historical development exposure is disclosed.
## Identical-input pilot
2,048 training, 768 development samples; 390 development examples for threshold fitting, 378 in separate-group scoring. All three models use the same masked 128-token head/tail text, labels, records and threshold protocol.
| Model | Micro F1 | Macro F1 | Precision | Recall | Recall@5 | Recall@10 |
|---|---:|---:|---:|---:|---:|---:|
| embedding_lr | 0.242103 | 0.209738 | 0.158651 | 0.510774 | 0.319860 | 0.521320 |
| matched_view_sgd | 0.286470 | 0.199388 | 0.244633 | 0.345571 | 0.385762 | 0.539797 |
| matched_view_tfidf_lr | 0.266554 | 0.230450 | 0.181347 | 0.502793 | 0.404269 | 0.585293 |

E5 failed the predeclared gate: Micro F1 was more than 0.03 below matched SGD and Recall@10 did not improve by 0.03. Full embedding generation and full embedding LR training were **not executed**. No full 43,310-record embedding cache exists; pilot models and predictions are retained. Stop/resume logic reuses completed outcomes instead of rerunning failed experiments. The positive full-cache branch is implemented but was not exercised end-to-end.
## Resources and execution integrity
3 CPU cores, 9.7 GiB RAM; no GPU. Added only optional ONNX/tokenizer runtime dependencies, no PyTorch. E5 is the pinned quantized public `Xenova/multilingual-e5-small` export, base model MIT; frozen mean-pooled 384-dimensional vectors, `query:` prefix. The 240-token synthetic timing probe projected over 45 minutes and was not used for classification. The separate 128-token real-data timing pilot used 6.203 seconds /128 records, projecting 34.98 minutes for a full run. This is an estimate, not executed full runtime. Peak measured pilot RSS 1.664 GiB; full sparse run peak 2.505 GiB. Full-text SGD fit 75.09 seconds, plus 147.48 seconds for TF–IDF feature preparation. Pilot classifier fitting durations were not individually instrumented; no fabricated timing supplied.
Optional native files and large encoder files failed repeated integrity checks. Validated wheel copies are materialized into a private /tmp runtime; encoder bytes are reconstructed from 29 verified small chunks and loaded into RAM. Final pilot passed canonical model and native checks. Cause of the earlier file changes is not established; quarantined bad copies remain local and are excluded from the recovery export. See `reports/semantic_v3_runtime_audit.json`.
English/Hindi/Marathi/Hinglish tokenization/inference smoke checks produced finite normalized embeddings. No multilingual legal-classification accuracy is established. Retain production; no new calibration/conformal fitting performed.
## Artefacts and reproduction
`artifacts/v3_semantic_001/`: full masked SGD, pinned encoder chunks/wheel and provenance. `artifacts/v3_semantic_002/`: three genuine pilot models, score arrays, record order, development roles, model card and results. Aggregate evidence: `reports/semantic_v3_results.json`, `reports/semantic_v3_comparison.csv`, `reports/semantic_v3_preservation.json`.
```bash
python -m pip install -e ".[semantic]"
python scripts/train_semantic_cpu.py
# On restore, reacquire only public frozen encoder assets:
python scripts/train_semantic_cpu.py --stage encoder
python scripts/semantic_backup.py verify /workspace/LawGuard-V3-Semantic-Checkpoints
# Restore only missing/identical files; refuse different existing files:
python scripts/semantic_backup.py restore /workspace/LawGuard-V3-Semantic-Checkpoints --artifacts-only --output /path/to/recovered-checkout
```
New runs must use a new run_id for changed configurations. Data and model artefacts remain local-only. Remaining limitations: unrecovered historical masking implementation, short-view information loss, court-to-citizen domain mismatch, unreviewed citizen labels, and earlier runtime/storage integrity faults mitigated rather than explained.

## Final Phase 2 verification
22 targeted test cases passed across the final 21-case ML/backup suite and the additional artefact-only restore test. Production, calibration and split SHA-256 verified unchanged. Large binary and large text-encoded bundles initially verified, and the latter actually restored, but later checksum checks detected changed parts. Those large bundles are NOT the verified delivery and are retained only for diagnostics; fault cause remains unresolved.

The smaller `/workspace/LawGuard-V3-Semantic-Checkpoints` contains 26 files in three checksummed text-encoded parts: actual trained classifiers, predictions, configurations, source and aggregate evidence. It was verified across calls and actually restored to a fresh directory. All four restored classifiers produced finite 50-label outputs on an explicitly synthetic engineering fixture; the E5 head used the existing canonical pretrained encoder. This minimal backup intentionally excludes reproducible public encoder weights/runtime wheels and original datasets, available from pinned source URLs and existing data backups. See `reports/semantic_v3_checkpoint_restore.json`. Preserve all parts and manifest; always verify checksums before restoration. Native/storage fault causes remain an external environment limitation, despite successful minimal-checkpoint recovery tests.
