# Transformer execution blocker — 2026-11-26

Local inspection found no NVIDIA driver or GPU (`nvidia-smi` is unavailable), three CPU cores, 9.7 GiB RAM, 7.5 GiB initial free disk, and no installed `torch`, `transformers`, `accelerate`, or `mlflow` packages. The genuine filtered dataset contains 61,493 long legal narratives, with a median of 496 tokens and p95 above 4,202 tokens. Full 512-token fine-tuning of DistilBERT and InLegalBERT is therefore deferred to the documented GPU workflow.

No transformer checkpoint or transformer performance metric is claimed in Phase 1. The executable PyTorch/Hugging Face workflow is implemented in `ml/training/train_transformer.py`; the generic and legal configurations remain unexecuted until suitable compute and secure dataset transfer are available.

