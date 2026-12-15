# Progress

## Hugging Face deployment attempt — 2026-12-07

- Secure token authentication succeeded for the intended account.
- Docker Space creation was rejected with HTTP 402: provider reports free cpu-basic Docker/Gradio hosting now requires PRO. No Space, model upload or paid resource was created.
- Prior expectation of free Docker Space hosting is superseded by the observed provider response. Public inference remains blocked by backend hosting.

## Free backend packaging — 2026-12-07

- Added and executed `scripts/package_hf_space.py`, producing an allow-listed Docker Space package with the serving model, calibration and legal correspondence only; no source records, existing accounts, uploads or case databases are copied.
- Hugging Face deployment awaits secure workspace authentication. Free ephemeral storage is suitable for synthetic demonstrations, not durable case storage. No upload or cloud deployment is claimed.

## Vercel live API diagnosis — 2026-12-07

- Verified public landing returns 200 but guest/health requests return Vercel `DNS_HOSTNAME_RESOLVED_PRIVATE` from the localhost rewrite.
- Replaced build-time rewrites with a runtime API proxy that forwards only required headers and returns explicit configuration/unavailability errors. Vercel requires a public HTTPS backend; local development retains localhost.
- Backend deployment remains blocked by unavailable hosting credentials and the local-only model/data policy. No external model upload or simulated inference was introduced.

## Temporary guest access — 2026-12-06

- Visitors can enter the workspace without supplying login credentials. Each browser session receives its own analyst identity and cannot access other users' cases or administrator tools.
- Set `LAWGUARD_GUEST_ACCESS=0` on the backend to disable new guest sessions. A deployed backend with model artefacts is still required for inference.

## Vercel preparation — 2026-12-06

- Added a frontend Vercel configuration using the native Next.js build; select `apps/web-next` as the project Root Directory.
- Verified authenticated GitHub account Maaz1707 and configured repository-local future commit identity to its GitHub noreply address.
- Full API operation still requires a separately hosted backend and `LAWGUARD_API_INTERNAL_URL`; frontend deployment alone does not deploy models or the database.

Last updated: 2026-11-26 UTC

## Phase 1 status

- [x] Empty repository and compute environment inspected.
- [x] Monorepo structure and persistent documentation initialized.
- [x] Primary URLs checked for accessibility.
- [x] Licensed LeSICiN split files acquired and checksum-verified (66,074 case records).
- [x] Source records inspected and statistical reports generated.
- [x] Official-source candidate IPC-to-BNS correspondence extracted (505 pairs; all unreviewed).
- [x] Filtered/cleaned datasets and inspection workbook generated locally (61,493 records).
- [x] Leakage-resistant split manifests generated with zero cross-split group violations.
- [x] Two genuine conventional baselines trained and evaluated on the isolated test set.
- [x] Legal/generic transformer workflows implemented; explicit local compute blocker evidenced.
- [x] Automated tests executed (17 passed on 2026-11-26).

## Known blockers

- IL-TUR record files return HTTP 401 because the Hugging Face repository is gated; metadata remains accessible.
- The LeSICiN GitHub repository has no declared repository licence. Record acquisition therefore uses the CC BY 4.0 Zenodo release.
- The ILSiC GitHub repository is MIT-licensed code but does not publish the underlying dataset in its repository tree.
- No local GPU is available; the machine has 3 CPU cores, 9.7 GiB RAM, and 7.5 GiB disk.
- No qualified legal reviewer has validated candidate BNS mappings.

## Measured outcomes

- Official source partitions: 42,835 train, 10,200 development, 13,039 test.
- Selected coverage set: 50 IPC labels linked to 49 candidate BNS provisions; 61,493 records retained.
- Derived split: 38,772 train, 4,538 validation, 4,541 calibration, 12,362 isolated test; 1,280 leakage conflicts excluded.
- TF-IDF one-vs-rest logistic regression: test micro F1 0.7221, macro F1 0.6578.
- TF-IDF ComplementNB: test micro F1 0.4483, macro F1 0.3693.
- LawGuard-Bench: 1,522 genuine unreviewed candidates; zero validated examples, synthetic examples, counterfactual examples, or reviewer approvals.

## Phase 1 disposition

The data foundation, correspondence candidates, annotation infrastructure, reproducible conventional baselines, evaluation, and tests are complete. Phase 2 can begin for evidence retrieval and statutory-condition engineering, but BNS supervision, benchmark validation, privacy release approval, IL-TUR access, and GPU transformer execution remain blocked.

## Phase 2 status

- [x] Independently reproduced Phase 1 counts, hashes, and frozen-test metrics exactly.
- [x] Preserved the original split manifest and all Phase 1 datasets/models/reports.
- [x] Split the 4,541-record calibration partition into 2,270 Platt-fit and 2,271 conformal-fit records with zero group crossings.
- [x] Fitted per-label Platt calibration and label-conditional split conformal uncertainty for all 50 IPC labels.
- [x] Compared the hybrid uncertainty pipeline with the frozen baseline on the isolated test set without test-based tuning.
- [x] Integrated the genuine logistic model through a model-agnostic inference backend with feature evidence.
- [x] Implemented local FastAPI analysis, mapping-review, and annotation-review endpoints.
- [x] Implemented a responsive local review console with explicit IPC/candidate-BNS/reviewed-BNS separation.
- [x] Enforced an empty-by-default qualified-reviewer registry and append-only review events.
- [x] Added conservative statutory-rule abstention; no conditions or recommendations are fabricated.
- [x] Added executable Colab and Kaggle notebooks with split verification, checkpoint export, and guarded local integration.
- [x] Expanded privacy redaction and audited all 61,493 cleaned records without writing samples.
- [x] Executed 36 automated tests successfully.

## Phase 2 measured outcomes

- Test Brier score: 0.045969 raw → 0.027772 calibrated.
- Test 15-bin ECE: 0.096452 raw → 0.002995 calibrated.
- Test positive/negative label-instance conformal plausibility coverage: 0.901696 / 0.897912 at alpha 0.1.
- Frozen baseline decisions remain the serving decisions: micro F1 0.722109, macro F1 0.657805.
- Synthetic privacy fixtures: 9/9 entities detected with no fixture false positives; this does not establish anonymisation.
- Additional potential privacy findings: 34,466 of 61,493 cleaned records; publication remains blocked.
- Legal mapping validations: 0. Reviewed statutory condition sets: 0. Legally reviewed BNS recommendations: 0.

## Phase 2 remaining blockers

- No genuinely qualified reviewer is registered, so review approvals remain unavailable by design.
- The statutory-condition registry is empty pending official-source legal authoring and review.
- No transformer training was executed; notebooks are ready but no checkpoint or transformer metric is claimed.
- Human privacy review and dataset release approval remain outstanding.
- Managed browser-preview relay timed out; API/UI structure and behavior were verified by automated tests, but visual browser QA is not claimed.

## Phase 3 resume checkpoint — 2026-12-03

- Recovered the interrupted `README.md` with verified startup, research, data-policy and deliverable links.
- Preserved Phase 1/2 datasets, split manifests, model/calibration artefacts and experiment evidence; no original artefact was overwritten.
- Implemented the persistent versioned API, authentication/RBAC, case isolation, documents, genuine inference, provenance graph, hybrid retrieval, temporal checks, allegation extraction, contradiction detection, clarification, uncertainty policy, rules, review queues, audit and benchmark infrastructure.
- Added complete operational workspaces for cases/documents/timeline, human review, mapping review, statutory rule authoring/review, benchmark annotation and administration, in addition to the existing analysis/research/graph/dataset/model/audit screens.
- Added privacy-gated optional OpenAI-compatible grounded explanations; local deterministic evidence output remains the default and unverified citations force fallback.
- Fixed a Phase 3 persisted-analysis ID defect that previously returned the transient Phase 2 response ID instead of the database Analysis ID.
- Enforced qualification references for both mapping and statutory-rule legal validation, including administrators.
- Production frontend builds 22 pages. Native standalone web startup and warm API health are verified on ports 3000/3001.
- Final regression completed: 51 Python tests and four Chromium journeys pass; the production build/type check and Compose configuration validation pass.
- Mapping review now paginates across all 505 source pairs; all required operational workspaces exercised live API responses in the final browser suite.
- Resolved the production npm audit finding by overriding Next.js's nested PostCSS to the patched 8.5.34 line; the final production audit reports zero vulnerabilities.
- External blockers remain: no GPU transformer run, no qualified legal approvals, no privacy clearance, no validated multilingual/speech evidence, no authorised public deployment, and rootless-Docker VFS disk amplification preventing a full Compose runtime on this host.

## Presentation-ready product checkpoint — 2026-12-03

- Reworked the public landing, sign-in, home, analysis, cases, law search and help experiences around a plain-language Describe → Analyse → Clarify → Understand → Review journey.
- Simplified role-aware navigation to Home, New analysis, My cases, Explore laws and Help; expert, research and administration tools now appear only to authorised roles in separate groups.
- Added clearly labelled synthetic demonstration cases, English/Hindi/Marathi capability guidance, persistent clarification and reassessment, expert-review submission and a downloadable case summary.
- Grounded every displayed model prediction in its exact locally indexed statutory entry before supplemental semantic retrieval; candidate IPC predictions and unreviewed BNS correspondence remain visibly distinct.
- Production build generates 23 pages. Final verification: 51 Python tests and five Chromium journeys pass, including genuine inference, clarification persistence, download, saved case, law search, accessibility and mobile layout.
- The owner-authenticated HTTP preview is configured on port 3000; shared desktop automation remains unavailable, so visual inspection used actual Playwright renders and refreshed screenshots.

## Public repository checkpoint — 2026-12-04

- Prepared the Git tree for GitHub publication without adding local-only legal records, model artefacts, workbooks, databases, uploads, reviewer identities or credentials.
- Browser-test credentials now come only from environment variables; generated case uploads are explicitly ignored.
- CI runs the source-only test subset available from a public checkout and retains the full local 51-test evidence in the existing test report.



## Recovery checkpoint
Authenticated GitHub source restored at commit83efc674f057118789b8bd9e31d8fe9dbbd08b46. Local-only prior artefacts were absent from this executor. All six official LeSICiN files reacquired and checked against published MD5 values; no data uploaded. Original preprocessing/split/calibration/model scripts are rebuilding missing local outputs with original fixed parameters. Recovery logs/configs and original experiment backups: artifacts/recovery_001/. Original GitHub experiment/report evidence is preserved; reconstructed objects will be distinguished from retrieved originals unless checksums match. Later uncommitted V2/A–C source and experiment snapshots were not in GitHub; exact recovery is not claimed. Downloadable GitHub source archive and complete Git bundle are in /workspace/.

## Recovery verification complete
GitHub commit `83efc674f057118789b8bd9e31d8fe9dbbd08b46` restored. Six official dataset files MD5-verified; original split and calibration-role SHA-256 reproduced. Rebuilt LR test Micro F1 0.7230989612, Macro F1 0.6585868886; rebuilt NB Micro F1 0.4477276260. These reconstructed weights/calibration are NOT byte-identical originals; historical experiment reports remain unchanged.
Frontend production build passed; recovered Python regression 52 passed (2 deprecation warnings). Chromium verified landing, isolated guest session, genuine inference and downloadable synthetic-case summary with no page errors. Backend/Next.js running locally on ports 3001/3000. Owner-only HTTP preview configured. Source/model and private-data backups stored under `/workspace/`. No datasets or models uploaded publicly. Later unpushed V2/Phase A–C exact source and experimental artefacts remain unrecovered.
Evidence: `artifacts/recovery_001/recovery_verification.json`, `reconstructed_experiment.json`, `reconstructed_nb_experiment.json`, `final_pytest.log`, `browser_verification.json`, `service_health.json`.

## GitHub recovery release
Added durable aggregate recovery evidence under `reports/recovery/` and clarified historical versus reconstructed metrics in README. Added `python scripts/start_local.py` to start the genuine local API and production website together; verified HTTP 200 frontend/health and HTTP 201 isolated guest session on alternate ports. Pre-push regression: 52 passed (2 dependency deprecation warnings). Original application remains healthy on ports 3000/3001. Private data/models, case records and credentials remain excluded from Git; a fresh checkout requires local artefact restoration.

## LawGuard 3.0 statutory knowledge checkpoint
Acquired official snapshots yield 575 IPC and 358 BNS source entries, plus a separate 567-entry older IPC version. All original 505 candidate pairs resolve to source text; no approvals or legal equivalence inferred. Full-corpus retrieval and graph ingestion are separate from unchanged ML ranking. Original production model/calibration/split hashes verified unchanged. Machine-extracted reading hints and exceptions remain unreviewed; unknown facts do not satisfy conditions. BNS 106(2) later commencement and exhaustive amendment/judicial-effect status remain unresolved. Code, provenance, limitations and reproduction commands are in LAWGUARD_V3_PROGRESS.md; local-only full text/PDF recovery archive exported separately.

V3 final verification: 60 tests passed; 23-page production build and current Chromium integration journey passed. Source corpus and recoverable archive are independently checksum-verified; baseline model/calibration/split hashes remain unchanged. Current-law certification and qualified review remain outstanding.

## V3 semantic CPU experiment
New full-text masked SGD dev Micro/Macro F1 0.536852/0.477989 (full-dev threshold-tuned; exact historical 0.5430 recipe unavailable). Identical 2,048-train /378-scored-development pilot: E5 LR Micro F1 0.2421, SGD 0.2865, TF-IDF LR 0.2666. E5 failed predeclared performance gate; no full embedding cache/training or production promotion. Original model/calibration/split hashes unchanged. Full provenance, comparison protocols, resource measurements and mitigated native-file integrity failures: LAWGUARD_V3_PROGRESS.md and reports/semantic_v3_*.

Semantic release verification: 22 targeted test cases passed across the final ML/backup suite and added artefact-only restore test. Large binary and text bundles later failed checksums despite an earlier successful restore. The smaller three-part checkpoint backup was verified across calls and actually restored; all four classifiers were exercised, using the existing pinned public encoder for E5. Deliver only the minimal checkpoint bundle; large bundles are diagnostic copies. Integrity fault cause remains unresolved. Production hashes remain unchanged.
