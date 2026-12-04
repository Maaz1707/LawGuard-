# Research methodology

The study is an empirical multi-label legal-statute identification experiment with a separate candidate statutory-correspondence layer. Dataset statistics are computed directly from acquired files. Exact duplicates are identified by normalized-text SHA-256. Approximate near duplicates use a reproducible 64-bit signed hashing-vectorizer signature over bounded beginning/end excerpts, four LSH bands, and Hamming distance at most three. Leakage checks cover official partitions and available group identifiers.

Provision selection is coverage-driven: candidate labels must be IPC provisions, have sufficient source support, and have an official correspondence row. Up to 50 labels are selected by training frequency, subject to mapping availability; the exact threshold and counts are saved. Original labels remain intact and partial mappings are flagged.

Models are compared on the same isolated test partition. Validation data is used for per-label threshold selection. Reported metrics include micro/macro F1, precision, recall, per-label F1, Hamming loss, exact match, latency, and peak process memory. Seeds, configurations, dataset fingerprints, and artefact hashes are recorded.

Limitations include historical court-language domain shift, label incompleteness, privacy risk, temporal change from IPC to BNS, correspondence that is not legal equivalence, and the absence of qualified legal validation in Phase 1.

## Phase 2 uncertainty protocol

The Phase 1 calibration partition is split by leakage group into independent probability-calibration and conformal-fit subsets. Per-label Platt calibration is fitted on the first. Label-conditional split-conformal positive/negative plausibility thresholds are fitted on the second with a pooled marginal fallback only when per-label support is insufficient. Alpha is fixed before test access.

The frozen Phase 1 validation thresholds remain the classification decision rule. Calibrated probabilities and conformal states are reported as additional evidence, avoiding post-hoc threshold selection on test. Brier score, global ECE, marginal positive/negative coverage, and uncertainty rate are reported with their scope limitations.

The privacy evaluation uses explicitly synthetic entity fixtures plus an aggregate-only scan of local cleaned records. Synthetic precision/recall is a software regression metric and cannot demonstrate real-corpus anonymisation.

