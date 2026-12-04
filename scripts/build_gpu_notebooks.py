#!/usr/bin/env python3
"""Generate executable Colab and Kaggle transformer-training notebooks."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SPLIT_SHA256 = "76885d96f6b7488cf41d21d8d25c9a52b247caed024da8fa7fece5cd736c3636"


def markdown(source: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": source.splitlines(keepends=True)}


def notebook(platform: str) -> dict:
    colab = platform == "colab"
    root = "/content/lawguard" if colab else "/kaggle/working/lawguard"
    archive = "/content/lawguard_secure_bundle.zip" if colab else "/kaggle/input/lawguard-secure-bundle/lawguard_secure_bundle.zip"
    cells = [
        markdown(f"""# LawGuard transformer training — {platform.title()}

This notebook performs genuine IPC multi-label transformer fine-tuning from the Phase 2 secure training bundle. It does not create BNS targets, fabricate checkpoints, or claim legal validation. Run it only in a private session after dataset-transfer and privacy approval.

The frozen split manifest is verified before training. Validation drives early stopping; the calibration and conformal partitions are not used for model fitting. The independent test partition is evaluated only after training by the repository training script."""),
        code("""from pathlib import Path
import hashlib, json, os, platform, shutil, subprocess, sys, zipfile
print({"python": sys.version, "platform": platform.platform()})
try:
    import torch
    print({"torch": torch.__version__, "cuda_available": torch.cuda.is_available(), "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None})
except ImportError:
    print("PyTorch will be installed in the next cell.")
"""),
        code("""subprocess.run([
    sys.executable, "-m", "pip", "install", "-q",
    "torch>=2.4", "transformers>=4.45", "accelerate>=1.0",
    "scikit-learn>=1.5", "pandas>=2.2", "numpy>=2.0", "pydantic>=2.10"
], check=True)
"""),
        code(f"""PROJECT_ROOT = Path({root!r})
SECURE_BUNDLE = Path({archive!r})
if not SECURE_BUNDLE.exists():
    raise FileNotFoundError(
        f"Secure bundle not found at {{SECURE_BUNDLE}}. Upload/mount the privately transferred LawGuard bundle; do not use a public dataset."
    )
if PROJECT_ROOT.exists():
    shutil.rmtree(PROJECT_ROOT)
PROJECT_ROOT.mkdir(parents=True)
with zipfile.ZipFile(SECURE_BUNDLE) as handle:
    for member in handle.infolist():
        target = (PROJECT_ROOT / member.filename).resolve()
        if PROJECT_ROOT.resolve() not in target.parents and target != PROJECT_ROOT.resolve():
            raise ValueError("unsafe archive path")
    handle.extractall(PROJECT_ROOT)
print("Extracted secure bundle to", PROJECT_ROOT)
"""),
        code(f"""def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

required = [
    "datasets/processed/lawguard_dataset.csv",
    "datasets/processed/split_manifest.csv",
    "configs/transformer_generic.json",
    "configs/transformer_legal.json",
    "ml/training/train_transformer.py",
]
missing = [name for name in required if not (PROJECT_ROOT / name).exists()]
if missing:
    raise FileNotFoundError(f"Bundle is incomplete: {{missing}}")
actual_split_hash = sha256(PROJECT_ROOT / "datasets/processed/split_manifest.csv")
expected_split_hash = {EXPECTED_SPLIT_SHA256!r}
if actual_split_hash != expected_split_hash:
    raise ValueError(f"Frozen split hash mismatch: {{actual_split_hash}}")
print({{"split_manifest_sha256": actual_split_hash, "verified": True}})
"""),
        code("""# Choose exactly one genuine run configuration.
CONFIG_NAME = "transformer_legal.json"  # or transformer_generic.json
config = json.loads((PROJECT_ROOT / "configs" / CONFIG_NAME).read_text())
print({"model_name": config["model_name"], "target": config["target"], "output_dir": config["output_dir"]})
assert config["target"] == "IPC", "Candidate BNS mappings are not transformer ground truth"
"""),
        code("""import torch
if not torch.cuda.is_available():
    raise RuntimeError("A GPU runtime is required for this notebook. Select a GPU accelerator and rerun.")
command = [sys.executable, "ml/training/train_transformer.py", "--config", f"configs/{CONFIG_NAME}"]
subprocess.run(command, cwd=PROJECT_ROOT, check=True)
"""),
        code("""output_dir = PROJECT_ROOT / config["output_dir"]
experiment = output_dir / "experiment.json"
checkpoint = output_dir / "best"
if not experiment.exists() or not (checkpoint / "config.json").exists():
    raise RuntimeError("Training did not produce the required genuine checkpoint and experiment record")
record = json.loads(experiment.read_text())
assert record["target"] == "IPC; not BNS"
print(json.dumps(record, indent=2))
"""),
        code("""export_dir = Path("/content") if str(PROJECT_ROOT).startswith("/content") else Path("/kaggle/working")
archive_base = export_dir / f"lawguard_{output_dir.name}_export"
archive_path = Path(shutil.make_archive(str(archive_base), "zip", output_dir))
digest = sha256(archive_path)
(export_dir / f"{archive_path.name}.sha256").write_text(f"{digest}  {archive_path.name}\n")
print({"checkpoint_export": str(archive_path), "sha256": digest, "bytes": archive_path.stat().st_size})
"""),
        markdown("""## Local integration

Download both the checkpoint ZIP and its SHA-256 file. On the LawGuard machine run:

```bash
python scripts/integrate_transformer_checkpoint.py \
  --archive /secure/path/lawguard_checkpoint_export.zip \
  --expected-sha256 <sha256-from-notebook> \
  --model-id <unique-run-id>
```

Integration validates and registers the checkpoint as `integrated_unselected`. It does not replace the baseline automatically. A separate calibration/evaluation run must be completed before a transformer backend can be selected."""),
    ]
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
            "lawguard": {"platform": platform, "target": "IPC", "split_sha256": EXPECTED_SPLIT_SHA256},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def main() -> None:
    output = ROOT / "notebooks"
    output.mkdir(exist_ok=True)
    paths = {
        "colab": output / "LawGuard_Colab_Transformer_Training.ipynb",
        "kaggle": output / "LawGuard_Kaggle_Transformer_Training.ipynb",
    }
    for platform, path in paths.items():
        path.write_text(json.dumps(notebook(platform), indent=1), encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

