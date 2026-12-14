# LawGuard recovery status

## Retrieved, not reconstructed
- `/workspace/LawGuard-recovered`: authenticated clone of `Maaz1707/LawGuard-`, commit `83efc674f057118789b8bd9e31d8fe9dbbd08b46`; 210 tracked files including source, editable academic documents and PDFs.
- `/workspace/LawGuard-GitHub-backup.zip`: downloadable source/document backup of that commit.
- `/workspace/LawGuard-GitHub-history.bundle`: complete Git history currently available from that repository.
- `/workspace/LawGuard-legacy-backup`: separate older repository `Maaz1707/lawguard`. Its small proof-of-concept browser model is NOT the genuine 50-label research baseline and must not be substituted or presented as such.

## Official data reacquisition
All six original LeSICiN dataset files were downloaded from Zenodo record 6053791 and verified against the published MD5 checksums. Licence: CC-BY-4.0, verified from the official JSON export. Records remain local-only; no dataset was uploaded elsewhere.

## In progress
Preprocessing, split construction, workbook and benchmark reconstruction completed. Logistic Regression reconstruction is running using original hyperparameters. ComplementNB reconstruction completed; actual test Micro F1 0.447728 vs historical 0.448263 (not identical, retained separately). Rebuilt artefacts will be labelled reconstructed unless original hashes match. Original GitHub experiment files and reports are preserved. Logs: `/tmp/lawguard-baseline-recovery.log`, `LawGuard-recovered/artifacts/recovery_001/`.

## Verified checks
Source-only automated suite: 25 passed. Frontend production build: passed.

## Not yet recovered
Later uncommitted LawGuard 2.0/Phase A–C changes, their additional experiments and the research-freeze source archive were not in GitHub. No GitHub Releases or Actions artefacts contained them. Their exact recovery is NOT claimed. Original local-only model weights were absent; reconstruction is distinct from retrieval unless SHA-256 matches.

## Exact split recovery
The recreated split manifest SHA-256 exactly matches the original: `76885d96f6b7488cf41d21d8d25c9a52b247caed024da8fa7fece5cd736c3636`. Counts: 38,772 train; 4,538 validation; 4,541 calibration; 12,362 test. Calibration-role manifest SHA-256 also matches original. Inspection workbook exists (126 MiB). Eight official legal-source files reacquired locally; later Phase A extraction/integration source remains unrecovered. Authenticated Hugging Face account lists no Spaces or model repositories.

## Recovery verification complete
GitHub commit `83efc674f057118789b8bd9e31d8fe9dbbd08b46` restored. Six official dataset files MD5-verified; original split and calibration-role SHA-256 reproduced. Rebuilt LR test Micro F1 0.7230989612, Macro F1 0.6585868886; rebuilt NB Micro F1 0.4477276260. These reconstructed weights/calibration are NOT byte-identical originals; historical experiment reports remain unchanged.
Frontend production build passed; recovered Python regression 52 passed (2 deprecation warnings). Chromium verified landing, isolated guest session, genuine inference and downloadable synthetic-case summary with no page errors. Backend/Next.js running locally on ports 3001/3000. Owner-only HTTP preview configured. Source/model and private-data backups stored under `/workspace/`. No datasets or models uploaded publicly. Later unpushed V2/Phase A–C exact source and experimental artefacts remain unrecovered.
Evidence: `artifacts/recovery_001/recovery_verification.json`, `reconstructed_experiment.json`, `reconstructed_nb_experiment.json`, `final_pytest.log`, `browser_verification.json`, `service_health.json`.
