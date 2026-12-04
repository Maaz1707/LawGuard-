# Architecture

The monorepo separates web and API applications from data, knowledge, and ML layers. `scripts/` provides reproducible entry points. `datasets/raw` is immutable source material; `interim` holds normalized source records; `processed` holds redacted, validated tabular and JSONL exports. `knowledge/mappings` holds traceable candidate IPC-to-BNS relationships. `ml/training`, `ml/inference`, `ml/calibration`, and `ml/evaluation` contain reusable implementation modules. `artifacts` stores fitted pipelines and thresholds. `reports` stores generated evidence.

The data flow is acquisition → checksum/provenance verification → schema inspection → privacy-conscious normalization → duplicate grouping → label selection/mapping → group-aware splits → training → validation-only threshold selection → isolated test evaluation. Human legal review is a separate gate and cannot be inferred from model confidence.

## Phase 2 inference and review architecture

`InferenceBackend` is the model-independent boundary. The active `SklearnTfidfBackend` wraps the frozen Phase 1 logistic model, per-label Platt calibrators, conformal uncertainty states, and sparse linear feature contributions. A guarded Hugging Face adapter exists for future genuine checkpoints but refuses missing or incomplete models.

The 4,541-record calibration partition is deterministically split by leakage group into 2,270 probability-calibration and 2,271 conformal-fit records. Neither validation nor test is used for fitting. The API retains the frozen Phase 1 raw-probability threshold decision, displays the separately calibrated probability, and reports the conformal three-way state. This avoids treating the old validation thresholds as if they were tuned for calibrated scores.

The service output has three separate channels: IPC model predictions, official-source candidate BNS mappings, and legally reviewed BNS recommendations. The last channel requires an append-only authorized mapping review plus reviewed statutory conditions that are satisfied by verified facts. Because the statutory-condition registry and qualified-reviewer registry are currently empty, that channel correctly remains empty.

Narratives pass through the Phase 2 privacy redactor before inference. Raw requests are not persisted. The local FastAPI service exposes analysis and reviewer workflows; the static console consumes these endpoints. SQLite review data and reviewer identities are local-only.

