# Model Card — LawGuard IPC Baseline

**Model:** `tfidf_logreg_phase1+platt_conformal_v1`
**Target:** 50-label multi-label IPC classification
**Serving status:** active baseline
**Not a target:** BNS applicability, guilt, liability, legal outcome or legal correctness

The model uses a 40,000-feature TF–IDF representation and one-vs-rest logistic regression. Thresholds were selected on validation data. Independent sigmoid calibration used 2,270 leakage-group-separated calibration records; conformal fitting used a disjoint 2,271 records. The 12,362-record test split was excluded from fitting and selection.

Frozen test performance is micro F1 0.722109, macro F1 0.657805, precision 0.742530, recall 0.702781, exact match 0.250930 and hamming loss 0.037567. Calibrated Brier is 0.027772 and global ECE is 0.002995. The artefact SHA-256 is `c31a8bdb2f771a15816447987650ab6e8531a149b7189f932d77a4589582f9fd`; calibration SHA-256 is `e44eccd9714bb1ec78f4c78eec070be4fc15739a3cd017e283a99ec301135bb5`.

Use only as qualified decision support. Training data are judicial texts rather than fresh complaint narratives; domain, temporal, language and representation shift are material. English compatibility is required. Candidate BNS mappings are retrieved separately and are unreviewed. Abstain or request clarification when the language is unsupported, source evidence is absent, predictions are uncertain or material facts are missing.

Artefacts: `artifacts/tfidf_logreg/model.joblib`, `artifacts/tfidf_logreg_calibrated/calibration.joblib`. The model is local-only by repository policy. No transformer checkpoint exists.
