# Decision log

## 2026-12-07 — Hosting pricing gate

Do not provision paid Hugging Face hardware: the authorised target is free hosting, and the create-Space API returned HTTP 402 requiring PRO for cpu-basic Docker/Gradio Spaces. Retain the prepared package while selecting an available free backend option.

## 2026-12-07 — Free Space demonstration scope

Package the backend using an explicit file allow-list, pin the saved model's scikit-learn version, disable administrator bootstrap and use a new empty reviewer registry. Treat free Space storage as ephemeral and restrict the demonstration to synthetic inputs until durable storage and privacy approval exist.

## 2026-12-07 — Runtime API proxy

Use a server-side route proxy so hosted frontend API failures are structured and backend configuration is read at runtime. Do not default Vercel requests to localhost. Backend service provisioning and authorised model transfer are prerequisites to public inference.

## 2026-12-06 — Temporary public guest sessions

Implement anonymous entry through isolated server-issued analyst sessions rather than a shared account. Keep ownership and reviewer permissions enforced. Guest access is reversible through `LAWGUARD_GUEST_ACCESS`.

## 2026-12-06 — Vercel frontend deployment

Use Vercel's native Next.js build from `apps/web-next`; retain the standalone preparation command for Docker/local operation. Keep the existing repository and use the authenticated owner's GitHub noreply identity for future commits. Backend hosting remains separate.

## 2026-11-26 — records source

Use Zenodo record 6053791 as the authoritative LeSICiN record source because it publishes checksums and a CC BY 4.0 licence. Treat GitHub code as contextual only because its repository API declares no licence.

## 2026-11-26 — redistribution posture

Keep all row-level raw and derived legal data, workbooks, and models outside public Git by default. This is stricter than the upstream CC BY licence and protects against accidental personal-information exposure. Commit only scripts, schemas, aggregate reports, and provenance metadata.

## 2026-11-26 — BNS status

Official correspondence establishes a source-backed candidate relationship, not legal equivalence. All mappings start with `legal_review_status=unreviewed`; model training targets source IPC labels unless a separately versioned and reviewed BNS target is available.

## 2026-11-26 — evaluation isolation

Respect official train/dev/test partitions. Use development data for threshold selection and report final metrics once on the official test split. Hash-based duplicate groups crossing partitions are reported and excluded or grouped before any derived split.

## 2026-11-26 — coverage set

Select the 50 highest-frequency training IPC labels that have at least 20 training records and an official NCRB correspondence. This produces 49 distinct candidate BNS provisions because the official table includes many-to-one relationships. Preserve all source labels even when only a subset determines filtering.

## 2026-11-26 — leakage precedence

Preserve official test records and exclude train/dev records in exact or approximate duplicate groups that touch test. Preserve eligible official train records and exclude conflicting dev copies. Split the remaining official dev groups approximately evenly into validation and calibration with a deterministic multi-label-aware greedy objective.

## 2026-11-26 — baseline tracking

Use JSON experiment records and artefact SHA-256 hashes because MLflow is not installed locally. The primary baseline is balanced one-vs-rest `LogisticRegression` over 40,000 TF-IDF features; ComplementNB is the additional conventional baseline. Tune per-label thresholds on validation only.

## 2026-11-26 — transformer disposition

Implement generic DistilBERT and InLegalBERT PyTorch/Hugging Face workflows but do not run them on the three-core, CPU-only machine. Record this as a compute blocker and make no transformer metric or checkpoint claim. Execute later on secure GPU compute without changing the isolated test manifest.

## 2026-11-26 — benchmark status

Populate only genuine source candidates that can be selected without legal judgment. Do not auto-assign ambiguous, incomplete, counterfactual, or validated multilingual status. Phase 1 therefore has 1,522 unreviewed candidates and zero validated benchmark examples.

## 2026-11-26 — Phase 2 calibration protocol

Split only the existing calibration partition, by leakage group and stable seeded hash, into disjoint probability-calibration and conformal-fit subsets. Fit per-label Platt models on the first subset and label-conditional split-conformal thresholds on the second. Do not read validation or test during fitting.

## 2026-11-26 — serving decision policy

Keep the frozen Phase 1 raw-probability threshold decision as the IPC prediction. Display Platt-calibrated probabilities and conformal states as separate confidence/uncertainty information. Do not reuse the old validation thresholds as if they were tuned for the new calibrated probability scale. Test results are reported once after this policy is frozen.

## 2026-11-26 — conformal claim boundary

Describe coverage only as marginal positive/negative label-instance plausibility coverage under exchangeability. Do not claim simultaneous case-level coverage, legal correctness, or calibrated BNS confidence.

## 2026-11-26 — legal review gate

Use an empty-by-default, local, Git-ignored reviewer registry. Only active reviewers with an explicit capability and qualification reference may write review events. Even a legally validated mapping cannot become a BNS recommendation until a reviewed statutory-condition set exists and all required verified facts satisfy it.

## 2026-11-26 — privacy gate

Expand deterministic redaction and measure it on explicitly synthetic fixtures, then run only an aggregate full-dataset audit. Keep publication blocked because rule-based results cannot prove anonymisation; do not write detected names or identifier samples into reports.

## 2026-11-26 — transformer portability

Generate Colab and Kaggle notebooks that verify the frozen split hash and export genuine checkpoint archives with SHA-256 hashes. Local integration registers a checkpoint as `integrated_unselected`; it cannot replace the baseline until separate calibration and frozen-test evaluation are completed.

## 2026-11-26 — local-only interface

Keep the annotation/mapping console local because it exposes restricted narratives and reviewer data and lacks production identity controls. Do not publish it through Sites or bind the API publicly.

# Phase 3 decisions — 2026-12-03

- **ADR-P3-01 — Embedded provenance graph:** use NetworkX for the current 849-node graph because it is fully operational offline and avoids an unnecessary external graph service; retain a graph-compatible schema and versioned ingestion.
- **ADR-P3-02 — Same-origin bearer application:** use short-lived signed bearer sessions in session storage and a same-origin Next.js proxy. Cookie CSRF is therefore not applicable; production CORS remains closed.
- **ADR-P3-03 — External explanation is opt-in twice:** external generation requires both provider enablement and explicit case-transmission authorisation. Any missing configuration, request failure or unverified generated citation returns the deterministic local template.
- **ADR-P3-04 — Qualified validation gate applies to role and evidence:** administrator role alone cannot approve mappings, benchmark ground truth or statutory rules. A recorded qualification reference and source evidence are required.
- **ADR-P3-05 — Standalone Next.js startup:** prepare `.next/standalone` during the build and start its server directly, avoiding the unsupported `next start` path for standalone output.
- **ADR-P3-06 — No CPU transformer theatre:** preserve executable GPU notebooks and the adapter, but do not perform an impractical CPU fine-tune or create a placeholder checkpoint on the 3-CPU/no-GPU host.
- **ADR-P3-07 — Patch nested build dependency without framework migration:** override Next.js's nested PostCSS to the compatible patched 8.5.34 line. This clears the production audit while avoiding an unplanned breaking Next.js 16 migration; the production build and browser suite verify compatibility.
- **ADR-P3-08 — Separate product and research vocabulary:** keep the primary case journey in plain language and expose calibration, conformal and dataset/model controls only through role-gated research workspaces. Technical evidence remains available to authorised reviewers in expandable details.
- **ADR-P3-09 — Exact-source grounding precedes semantic context:** prepend the exact indexed IPC statutory entry for every model-predicted section before narrative-similarity retrieval. This prevents an otherwise useful semantic result from displacing the provision the model actually predicted.
- **ADR-P3-10 — Public source, private research artefacts:** publish implementation code, schemas, aggregate results, provenance and documentation, while keeping row-level legal records, inspection workbooks, trained weights, local databases, uploads and reviewer data outside Git. Public CI therefore verifies the reproducible source-only subset rather than pretending unpublished artefacts exist.
