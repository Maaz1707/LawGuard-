# LawGuard Phase 2 completion report

Date: 2026-11-26 UTC

## 1. Phase 1 reproduction and preservation

`scripts/verify_phase1.py` independently reloaded the genuine processed dataset, original split manifest, official mapping CSV, and frozen logistic artefact. It performed no fitting, calibration, threshold tuning, or model selection. It reproduced 42,835/10,200/13,039 source train/dev/test records, 61,493 filtered records, 60,213 included partitioned records, 50 IPC labels, 49 selected candidate BNS provisions, and 505 correspondence pairs.

The split-manifest SHA-256 remained `76885d96f6b7488cf41d21d8d25c9a52b247caed024da8fa7fece5cd736c3636`. The logistic artefact SHA-256 remained `c31a8bdb2f771a15816447987650ab6e8531a149b7189f932d77a4589582f9fd`. Frozen-test micro F1, macro F1, precision, recall, Hamming loss, exact match, and average precision reproduced exactly to the configured numerical tolerance. No Phase 1 dataset, model, or experiment report was replaced.

## 2. Calibration and conformal protocol

Only the existing 4,541-record calibration partition was divided. A seeded, stable-hash, leakage-group-disjoint assignment produced 2,270 probability-calibration records and 2,271 conformal-fit records, with zero group crossings. The original manifest hash before and after was identical. Test records used during fitting: zero.

All 50 labels had sufficient support for per-label Platt sigmoid fitting and label-conditional conformal thresholds; no pooled fallback was required. Split-conformal alpha is 0.1. Its coverage claim is marginal over positive and negative label instances under exchangeability, not simultaneous case-level coverage and not legal correctness.

## 3. Frozen-test comparison

The fitting protocol and API decision policy were frozen before Phase 2 test evaluation. Results target IPC labels only.

| System or diagnostic | Micro F1 | Macro F1 | Micro precision | Micro recall |
|---|---:|---:|---:|---:|
| Frozen Phase 1 serving decisions | 0.722109 | 0.657805 | 0.742530 | 0.702781 |
| Calibrated scores with old Phase 1 thresholds (diagnostic only) | 0.666168 | 0.553081 | 0.871274 | 0.539228 |
| Conformal definite-positive set alone | 0.544419 | 0.476447 | 0.399518 | 0.854244 |
| Frozen predictions requiring definite conformal support | 0.722109 | 0.657805 | 0.742530 | 0.702781 |

Applying old validation thresholds directly to the new calibrated scale increases precision but loses substantial recall, so it is not the serving decision rule. The API preserves frozen Phase 1 decisions, displays calibrated confidence, and displays conformal uncertainty separately. In this evaluation every frozen positive prediction also had definite conformal positive support, so the hybrid-support filter did not change F1 or precision. No test result was used to retune the policy.

Global label-instance Brier score improved from 0.045969 to 0.027772. Global 15-bin expected calibration error improved from 0.096452 to 0.002995. Because multi-label matrices contain many negatives, these global summaries must be read with the per-label calibration metadata rather than as standalone evidence of legal reliability.

Positive and negative label-instance plausibility coverage on test was 0.901696 and 0.897912. The uncertain-or-conflict state rate was 0.107101. These values do not measure BNS performance.

## 4. Working model-agnostic inference

The genuine logistic model is the active engine behind the `InferenceBackend` abstraction. The scikit-learn adapter supplies all 50 raw probabilities, Platt-calibrated probabilities, frozen validation thresholds, conformal states, and positive sparse-feature contributions. The API limits displayed positive predictions but retains the full internal output.

A guarded Hugging Face backend boundary and model registry are present. It refuses missing checkpoints and does not simulate output. A future InLegalBERT checkpoint can be integrated without changing the legal-service contract, but it cannot be selected until genuine calibration and frozen-test evaluation are completed.

## 5. Evidence and neuro-symbolic legal gate

For each IPC model prediction, the service retrieves traceable official correspondence rows, relationship type, effective date, source reference, and change warning. These are presented only as candidate BNS mappings.

The statutory-condition registry is intentionally empty because correspondence rows cannot establish offence elements. The rule engine therefore abstains and reports that qualified-reviewer conditions are unavailable. A legally reviewed BNS recommendation requires both an authorized `legally_validated` mapping review and a reviewed condition set satisfied by verified facts. Current mapping validations: zero. Reviewed condition sets: zero. Legally reviewed BNS recommendations: zero.

## 6. Annotation and mapping review interface

The local FastAPI service and responsive web console implement complaint analysis, mapping review history/submission, and paginated benchmark annotation. IPC predictions, candidate BNS mappings, and legally reviewed recommendations have separate response fields, visual panels, labels, and colors.

Review records are append-only SQLite events. The shipped qualified-reviewer registry is empty and local-only. Unregistered review attempts return HTTP 403. Tests demonstrate authorized behavior using explicitly synthetic temporary reviewers; no real approval was created.

The service binds only to localhost in documented commands, stores no raw analysis request, redacts before inference, and applies restrictive security headers. It is not production-authenticated and must not be published.

## 7. Transformer notebooks and integration

Executable notebook JSON was generated for Google Colab and Kaggle. Each notebook installs PyTorch/Transformers, requires a private secure bundle, validates the frozen split-manifest hash, rejects non-GPU execution, selects the generic or InLegalBERT IPC configuration, runs the genuine repository trainer, checks for a real checkpoint/experiment record, and exports a ZIP plus SHA-256.

`scripts/integrate_transformer_checkpoint.py` verifies the archive hash, prevents path traversal, requires a genuine config and IPC experiment record, and registers the checkpoint as `integrated_unselected`. It never silently replaces the active model.

Neither notebook was executed. No transformer checkpoint, metric, or BNS classification result is claimed.

## 8. Privacy protection and release evaluation

Phase 2 adds detection for titled person names, relationship names, address contexts, account contexts, voter ID-like values, passport-like values, and context-bound PIN codes, in addition to Phase 1 patterns. Redaction is idempotent and preserves tested statute numbers, dates, amounts, and prior placeholders.

The explicitly synthetic fixture suite contained nine expected entities and fourteen safe-text preservation checks. All passed with zero fixture false positives or false negatives. This small synthetic score is only a regression result, not proof of anonymisation.

The aggregate scan of all 61,493 cleaned records found additional potential identifiers in 34,466 records, including 151,145 titled-person, 36,408 relationship-person, and 9,861 address-context findings. No narrative or identifier sample was written to the report. This evidence strengthens, rather than removes, the publication block. Qualified human sampling, privacy risk assessment, licence review, and explicit release approval are still mandatory.

## 9. Verification

The final automated suite contains 36 passing tests: all 17 Phase 1 tests plus calibration separation, conformal behavior, artefact scope, Phase 1 reproduction, privacy evaluation, reviewer authorization, condition abstention, model-agnostic inference, official mapping queue behavior, API legal-status separation, security headers, and notebook contracts.

API smoke testing confirmed working status, analysis, annotation retrieval, and authorization denial. Managed visual-preview startup was repaired for the daemon's CLI contract, but the preview relay timed out waiting for port readiness. Browser visual QA is therefore not claimed; automated API and static-interface checks passed.

## 10. Remaining blockers and Phase 3 readiness

Ready for controlled Phase 3 integration: frozen baseline inference, probability calibration, uncertainty output, traceable candidate retrieval, feature evidence, local human-review workflows, transformer portability, and expanded privacy auditing.

Still blocked: qualified reviewer onboarding, reviewed statutory conditions, legal mapping approvals, validated LawGuard-Bench ground truth, human privacy release approval, actual GPU transformer training, transformer calibration/comparison, production identity controls, and any BNS classification-performance claim.

