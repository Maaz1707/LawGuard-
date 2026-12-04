#!/usr/bin/env python3
"""Safely validate and register a genuine cloud-trained transformer checkpoint."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--model-id", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9._-]{3,100}", args.model_id):
        raise SystemExit("model-id must contain only letters, numbers, dot, underscore, or hyphen")
    actual = sha256(args.archive)
    if actual.lower() != args.expected_sha256.lower():
        raise SystemExit(f"checkpoint archive checksum mismatch: {actual}")
    destination = ROOT / "artifacts/transformers" / args.model_id
    if destination.exists():
        raise SystemExit(f"destination already exists: {destination}")
    destination.mkdir(parents=True)
    with zipfile.ZipFile(args.archive) as handle:
        for member in handle.infolist():
            target = (destination / member.filename).resolve()
            if destination.resolve() not in target.parents and target != destination.resolve():
                raise SystemExit("unsafe path in checkpoint archive")
        handle.extractall(destination)
    config_files = list(destination.rglob("config.json"))
    experiments = list(destination.rglob("experiment.json"))
    if not config_files or not experiments:
        raise SystemExit("archive is not a complete LawGuard checkpoint export")
    experiment = json.loads(experiments[0].read_text(encoding="utf-8"))
    if experiment.get("target") != "IPC; not BNS":
        raise SystemExit("checkpoint experiment target is not the required IPC task")
    registry_path = ROOT / "artifacts/model_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {"version": "1.0.0", "models": []}
    registry["models"].append({
        "model_id": args.model_id,
        "type": "huggingface_transformer",
        "target": "IPC",
        "status": "integrated_unselected",
        "path": str(destination.relative_to(ROOT)),
        "source_archive_sha256": actual,
        "integrated_at": datetime.now(timezone.utc).isoformat(),
        "note": "Not selected for serving until separate calibration and frozen-test evaluation are completed."
    })
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    print(json.dumps(registry["models"][-1], indent=2))


if __name__ == "__main__":
    main()

