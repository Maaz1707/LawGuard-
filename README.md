# LawGuard

**LawGuard: An Evidence-Grounded, Neuro-Symbolic and Uncertainty-Aware AI Framework for Indian Legal Decision Support**

LawGuard is research decision-support software for supervised complaint analysis. It combines a genuinely trained multi-label IPC classifier with calibrated uncertainty, split conformal prediction, official-source IPC–BNS correspondence, local legal retrieval, multi-valued statutory reasoning, temporal analysis, clarification and auditable human review. It does **not** determine guilt, establish facts, provide legal advice or treat an unreviewed BNS mapping as legal ground truth.

![LawGuard landing page](reports/screenshots/landing-desktop.png)

## Recovery checkpoint

The GitHub source was recovered from `83efc674f057118789b8bd9e31d8fe9dbbd08b46`.
Original source files and historical results below are preserved. Reacquired official
dataset files passed published checksum checks; the rebuilt split manifest matches
the original SHA-256 exactly. Reconstructed Logistic Regression scored test Micro F1
**0.723099**, Macro F1 **0.658587**. Its weights and calibration are **not byte-identical**
to the original files. Recovery verification: **52 Python tests passed**, production
build passed, and Chromium verified guest access, genuine inference and summary download.
See [recovery evidence](reports/recovery/RECOVERY_STATUS.md).

Later unpushed V2/Phase A–C changes remain unrecovered. This checkout must not be
represented as the exact latest research freeze. Private records, model files,
workbooks, databases and credentials remain excluded from Git. A clone alone
therefore needs the owner's local artefact backup restored before inference works.
Restore the `artifacts/` directory from the private working-project backup; restore
the private data backup only if dataset/research workspaces are needed. Neither
backup should be committed or published.

After installation, restoring local assets and building the web application:

```bash
python scripts/start_local.py --check
python scripts/start_local.py
```

The launcher starts the real API and website together with isolated guest sessions.
Set a persistent `LAWGUARD_SECRET_KEY` for durable sessions. The generated default is
temporary local-development configuration; this command is not a public deployment.

## Historical verified state

- 66,074 genuine LeSICiN source cases; 61,493 filtered and 60,213 leakage-controlled records.
- Frozen splits: 38,772 train, 4,538 validation, 4,541 calibration and 12,362 test.
- 50 selected IPC labels; 505 official correspondence pairs; 49 distinct candidate BNS provisions for selected labels.
- TF–IDF OVR logistic regression: micro F1 0.722109, macro F1 0.657805, precision 0.742530, recall 0.702781.
- Calibrated Brier 0.027772 and global ECE 0.002995; conformal label-instance coverage is approximately 0.90 at alpha 0.1.
- 51 Python tests and 4 Chromium Playwright journeys pass.
- Zero legally approved mappings, zero reviewed statutory condition sets and zero validated benchmark ground-truth records.

These metrics measure IPC classification/reliability, not BNS applicability or legal correctness.

## LawGuard 3.0 legal knowledge snapshots

Independent IPC/BNS source retrieval now supports 575 IPC and all 358 enacted BNS
section entries from acquired official snapshots, with source pages/hashes and a
separate older IPC version. These counts are reference coverage, **not trained
classification coverage or qualified legal approval**. Later amendments, judicial
effects and BNS 106(2) commencement remain unverified. See
[implementation evidence and limits](LAWGUARD_V3_PROGRESS.md).

```bash
python scripts/build_statutory_corpus.py --download
python scripts/export_statutory_artifacts.py
```

Alternatively restore the owner’s separately exported statutory archive into the
repository root. Full statutory source copies stay out of Git; a source-only
checkout retains its correspondence-title fallback until the local corpus is built.

## Architecture and technology

The monorepo contains a Next.js/React/TypeScript/Tailwind web application, a versioned FastAPI API, SQLAlchemy persistence with PostgreSQL migration and SQLite local mode, scikit-learn/PyTorch model interfaces, a NetworkX provenance graph, BM25 + TF–IDF retrieval, explicit statutory rules, and Docker/Compose infrastructure. See [ARCHITECTURE.md](ARCHITECTURE.md) and [technical diagrams](docs/TECHNICAL_DIAGRAMS.md).

## Local installation

Python 3.12 and Node 22 are recommended. Run Python commands from the repository root.

```bash
python -m pip install -e '.[dev]'
cd apps/web-next
npm ci
npm run build
cd ../..
```

Create local secrets without committing them:

```bash
export LAWGUARD_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export LAWGUARD_ALLOW_BOOTSTRAP=1
```

Start the API:

```bash
uvicorn services.api.app:app --host 127.0.0.1 --port 3001
```

Start the web application in a second terminal:

```bash
cd apps/web-next
HOSTNAME=127.0.0.1 PORT=3000 LAWGUARD_API_INTERNAL_URL=http://127.0.0.1:3001 npm start
```

Open `http://127.0.0.1:3000`; API documentation is at `http://127.0.0.1:3001/api/docs`. Provision the first administrator through `POST /api/v3/auth/bootstrap`, then set `LAWGUARD_ALLOW_BOOTSTRAP=0`.

## Reproducible research commands

```bash
python scripts/acquire_datasets.py
python scripts/preprocess_dataset.py
python scripts/create_splits.py
python scripts/train_baselines.py
python scripts/create_calibration_protocol.py
python scripts/fit_calibration.py
python scripts/evaluate_hybrid.py
python scripts/evaluate_reliability_phase3.py
python scripts/benchmark_phase3.py
python scripts/verify_phase1.py
```

Acquisition honours provenance and licence gates. Do not rerun preprocessing or splitting when the goal is to reproduce the frozen reported experiment; use `verify_phase1.py` and the stored manifests instead. Transformer training workflows are in `notebooks/` and `ml/training/`. No transformer checkpoint or metric is claimed.

## Tests

```bash
pytest -q
cd apps/web-next && npm run build
LAWGUARD_E2E_EMAIL='your-local-test-account' \
LAWGUARD_E2E_PASSWORD='your-local-test-password' \
  npx playwright test
```

The browser suite uses installed Chromium and covers sign-in, case creation, genuine inference, explicit absence of legally reviewed BNS recommendations, research views, mobile layout, accessibility, console errors and failed requests.

## Deployment

Copy `.env.example` to `.env`, replace both secrets, and follow [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md). Compose defines PostgreSQL, API and web services with persistent volumes and health checks. Native local execution is verified. The backend image built successfully, but full Compose runtime on the development host was blocked by rootless Docker VFS disk amplification; no public deployment is claimed.

## Data, model and licence policy

Raw/interim/processed rows, uploads, workbooks, SQLite databases and model artefacts are local-only by default and excluded from Git. Dataset provenance and licence metadata are under `datasets/processed/`; the local inspection workbook is `datasets/processed/lawguard_dataset_inspection.xlsx`. Model artefacts are `artifacts/tfidf_logreg/model.joblib` and `artifacts/tfidf_logreg_calibrated/calibration.joblib`.

Public dataset release is blocked: 34,466 cleaned records were flagged for potential additional identifiers and require authorised privacy review. See [DATASET_CARD.md](DATASET_CARD.md), [MODEL_CARD.md](MODEL_CARD.md), [DATASET_POLICY.md](DATASET_POLICY.md) and [PRIVACY_ASSESSMENT.md](PRIVACY_ASSESSMENT.md). Upstream licences remain controlling; this repository does not grant redistribution rights over third-party data.

## Academic deliverables

- [Phase 3 completion report](PHASE3_COMPLETION_REPORT.md)
- [Final project audit](FINAL_PROJECT_AUDIT.md) and [traceability matrix](REQUIREMENT_TRACEABILITY_MATRIX.csv)
- [Final report](FINAL_PROJECT_REPORT.pdf) with editable Markdown/DOCX versions
- [Research manuscript](RESEARCH_PAPER_MANUSCRIPT.pdf) with editable Markdown/DOCX versions
- [Research results](RESEARCH_RESULTS.md), [test report](TEST_EXECUTION_REPORT.md) and [performance report](PERFORMANCE_REPORT.md)
- [Demonstration guide](DEMONSTRATION_GUIDE.md) and [viva guide](VIVA_PREPARATION_GUIDE.md)

## Limitations

No qualified legal validation, privacy clearance, transformer training, BNS performance, multilingual accuracy, speech transcription or public production deployment exists. External LLM processing is disabled by default and was not executed; the optional connector requires explicit provider and case-transmission opt-ins. LawGuard must remain under qualified human supervision.
