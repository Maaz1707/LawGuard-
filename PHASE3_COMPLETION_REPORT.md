# LawGuard Phase 3 Completion Report

Generated 3 December 2026. LawGuard remains research decision-support software, not legal advice.

## Preserved evidence

The Phase 1 model (`c31a8bdb…9fd`), split manifest (`76885d96…636`), calibration artefact (`e44eccd9…bb5`), processed data, 505 official correspondence rows and historical reports were not overwritten. The read-only Phase 1 reproduction still reports 66,074 source cases, 61,493 filtered cases, 60,213 partitioned cases and the frozen 38,772/4,538/4,541/12,362 train/validation/calibration/test allocation.

## Implemented and executed

- Persistent SQLAlchemy domain model with SQLite development operation, PostgreSQL migration SQL, referential integrity, indexes, transactions and backup/restore scripts.
- Scrypt passwords, signed expiring bearer sessions, four roles, server-side permissions, case ownership isolation, request IDs, rate limiting, upload controls, structured errors, security headers and redacted audit events.
- Versioned `/api/v3` API for accounts, cases, documents, real inference, clarification, retrieval, graph exploration, temporal assessment, rules, mapping review, benchmark review, research artefacts, registry, audit and health.
- Preserved TF–IDF logistic regression serving backend with Platt calibration, conformal state, feature contributions and official-source candidate mapping. No response is hardcoded.
- An 849-node, 1,515-edge NetworkX provenance graph containing 505 official correspondence edges; its integrity check reports zero missing provenance and zero legally validated edges.
- Local BM25 + TF–IDF statutory retrieval with metadata/effective-date filtering, citation verification, deterministic explanations and prompt-injection text stripping.
- Span-linked allegation extraction, potential date contradiction detection, 1 July 2024 temporal logic, multi-valued statutory rule evaluation, neutral clarification ranking and a unified uncertainty decision engine.
- TXT/PDF/DOCX/image ingestion with OCR, MIME/size checks, path sanitisation and explicit speech-transcription abstention when the unavailable local capability is requested.
- Professional Next.js/TypeScript/Tailwind interface with public, authentication, dashboard, analysis, knowledge, correspondence, datasets, research, models, audit, methodology and settings workspaces.
- Extended frozen-test reliability report, bootstrap intervals, per-label/stratified calibration, case-level conformal reporting, risk–coverage, distribution-shift proxy, charts and local performance measurements.
- Dockerfiles, Compose, PostgreSQL initial migration, health checks, secrets template and CI verification workflow.

## Actual results

The frozen Phase 1 logistic baseline remains selected: micro F1 0.722109, macro F1 0.657805, precision 0.742530, recall 0.702781, exact match 0.250930 and hamming loss 0.037567. ComplementNB remains lower at approximately 0.4483 micro F1. Phase 3 reporting reproduced raw/calibrated Brier 0.045969/0.027772 and ECE 0.096452/0.002995 on 12,362 test records. Macro per-label ECE is 0.007308; no label used the pooled unsupported-label fallback. These are IPC classification/reliability results, not BNS or legal accuracy.

Local synthetic performance probe: model load 869.7 ms; warm single-record inference mean 15.81 ms (p95 16.75); retrieval mean 3.77 ms; graph query mean 2.73 ms. Environment: 3 logical CPUs, 9.7 GiB RAM, no GPU.

## Verification

- `pytest -q`: **51 passed**, one upstream TestClient deprecation warning.
- `npm run build`: production build and TypeScript checking passed, 22 static pages generated.
- `npx playwright test`: **4 passed**; desktop/mobile flows, genuine inference, review/benchmark/rule/administration workspaces, accessibility, console and request checks.
- `docker compose config --quiet`: passed with verification-only environment values; PostgreSQL/API/web topology is syntactically valid.
- `npm audit --omit=dev --audit-level=high`: passed with zero production dependency vulnerabilities after applying the patched PostCSS override.
- Backend Docker image: built successfully (852 MB). Runtime and full Compose launch were blocked by the environment's rootless Docker VFS writable-copy requirement exhausting the limited disk; native local startup was verified instead.

## Validation boundaries

No transformer training ran and no transformer checkpoint exists because this host has no GPU and a full CPU fine-tune is not responsible. The executable Colab/Kaggle workflows remain available. No BNS accuracy exists. No mapping, statutory condition set or benchmark item is legally approved. The 1,522 benchmark items remain candidates unless a qualified reviewer records a decision. Public dataset release remains blocked: the aggregate audit flagged 34,466 records for possible additional identifiers. Speech transcription, production external translation and complete office-format ingestion remain unavailable. The shared visual browser bridge failed at initialisation, but installed Chromium/Playwright completed the browser verification.

## Readiness

LawGuard is ready for a supervised local academic demonstration and further qualified annotation. It is not ready for public dataset release, unsupervised legal use, production public deployment, BNS effectiveness claims or benchmark validity claims.
