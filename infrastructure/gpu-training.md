# Cloud GPU training workflow

The legal-transformer workflow was not executed locally because the Phase 1 machine has no NVIDIA device, only three CPU cores, 9.7 GiB RAM, and no PyTorch/Transformers installation. A full 61,493-record, 512-token InLegalBERT fine-tune would not be a responsible local run.

Use a private GPU worker with at least 16 GiB VRAM and encrypted storage. Copy the repository plus the locally generated, privacy-reviewed `datasets/processed` files through an approved secure channel. Do not publish the data as a public image layer.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e '.[transformer,dev]'
python ml/training/train_transformer.py --config configs/transformer_generic.json
python ml/training/train_transformer.py --config configs/transformer_legal.json
```

Keep the independent test manifest unchanged. Configure `MLFLOW_TRACKING_URI` only for an access-controlled tracker. Download `artifacts/*/best`, `experiment.json`, logs, and environment lock information; verify hashes before registering them. A completed run must contain genuine trainer state/checkpoints and measured metrics. This document is a workflow, not a claim that either transformer was trained.

