# Test Execution Report

Date: 3 December 2026 · Environment: Python 3.12, Node 22, Chromium, 3 CPUs, 9.7 GiB RAM, no GPU.

| Command | Result | Evidence |
|---|---|---|
| `pytest -q` | 51 passed in 8.97 s | One upstream Starlette/httpx TestClient deprecation warning |
| `python scripts/evaluate_reliability_phase3.py` | passed; 12,362 test records | `reports/phase3_reliability_evaluation.json` and two charts |
| `npm run build` in `apps/web-next` | passed | TypeScript checked; 22 static pages generated |
| `npx playwright test` | 4 passed in 9.7 s | `apps/web-next/test-results/playwright-results.json` |
| `docker compose config --quiet` | passed | PostgreSQL/API/web Compose topology validated |
| `npm audit --omit=dev --audit-level=high` in `apps/web-next` | passed; 0 vulnerabilities | Patched PostCSS override recorded in lock file |
| `python scripts/benchmark_phase3.py` | passed | `reports/phase3_performance.json` |
| `docker compose build api` | passed | image SHA `f258c978…92fb` during the run; temporary image later removed to recover disk |
| backend container start | blocked | rootless Docker VFS exhausted disk creating writable container layer |

Python coverage includes acquisition integrity, artefact checksums, mappings, schemas, preprocessing, split leakage, calibration isolation, inference, privacy, authorised reviews, notebooks, database/API access isolation, graph provenance, retrieval/citation checks, prompt-injection text, rules, temporal transition, allegation spans, contradictions, clarification, language gating and uploads.

Browser journeys cover public rendering/accessibility, sign-in, dashboard, complaint submission, genuine IPC inference, candidate BNS output, absence of reviewed BNS recommendations, research artefacts, mobile navigation, live cases/reviews/mapping/rules/benchmark/administration APIs, console errors and failed network requests. Screenshots are under `reports/screenshots/`.

Not executed: GPU transformer training, qualified legal-effectiveness testing, public-deployment security testing, production load testing, speech transcription and cross-browser Safari/Firefox testing.
