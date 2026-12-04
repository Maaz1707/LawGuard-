#!/usr/bin/env python3
"""Independently reproduce Phase 1 evidence without fitting or tuning anything."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.evaluation.metrics import multilabel_metrics


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def jsonl_count(path: Path) -> int:
    with path.open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def main() -> None:
    processed = ROOT / "datasets/processed"
    raw = ROOT / "datasets/raw/lesicin_zenodo_6053791"
    artifact_path = ROOT / "artifacts/tfidf_logreg/model.joblib"
    experiment_path = ROOT / "artifacts/tfidf_logreg/experiment.json"
    manifest_path = processed / "split_manifest.csv"

    source_counts = {name: jsonl_count(raw / f"{name}.jsonl") for name in ["train", "dev", "test"]}
    filtered = pd.read_csv(
        processed / "lawguard_dataset.csv",
        usecols=["record_id", "narrative", "selected_ipc_labels"],
        dtype=str,
    ).fillna("")
    manifest = pd.read_csv(manifest_path, dtype=str).fillna("")
    merged = filtered.merge(manifest[["record_id", "split"]], on="record_id", validate="one_to_one")
    split_counts = manifest.split.replace("", "excluded").value_counts().to_dict()
    included_count = int(sum(value for key, value in split_counts.items() if key != "excluded"))

    mapping = pd.read_csv(ROOT / "knowledge/mappings/ipc_bns_mapping.csv", dtype=str).fillna("")
    bundle = joblib.load(artifact_path)
    stored_experiment = json.loads(experiment_path.read_text(encoding="utf-8"))
    test = merged[merged.split == "test"]
    classes = list(bundle["classes"])
    mlb = MultiLabelBinarizer(classes=classes)
    mlb.fit([classes])
    y_true = mlb.transform(test.selected_ipc_labels.map(json.loads))
    scores = bundle["classifier"].predict_proba(bundle["vectorizer"].transform(test.narrative))
    reproduced_metrics = multilabel_metrics(
        y_true, scores, np.asarray(bundle["thresholds"], dtype=float), classes
    )
    metric_checks = {}
    for name in [
        "micro_f1", "macro_f1", "micro_precision", "micro_recall",
        "hamming_loss", "exact_match_ratio", "micro_average_precision",
    ]:
        stored = float(stored_experiment["test_metrics"][name])
        reproduced = float(reproduced_metrics[name])
        metric_checks[name] = {
            "stored": stored,
            "reproduced": reproduced,
            "absolute_difference": abs(stored - reproduced),
            "matches": bool(np.isclose(stored, reproduced, rtol=0, atol=1e-12)),
        }

    checks = {
        "source_total_is_66074": sum(source_counts.values()) == 66_074,
        "filtered_total_is_61493": len(filtered) == 61_493,
        "included_total_is_60213": included_count == 60_213,
        "test_count_is_12362": int(split_counts.get("test", 0)) == 12_362,
        "selected_ipc_labels_is_50": len(classes) == 50,
        "mapping_pairs_is_505": len(mapping) == 505,
        "candidate_bns_provisions_is_49": mapping[
            mapping.ipc_section.isin([label.split()[1] for label in classes])
        ].bns_section.nunique() == 49,
        "all_mappings_unreviewed": set(mapping.legal_review_status) == {"unreviewed"},
        "manifest_hash_matches_experiment": sha256(manifest_path) == stored_experiment["split_manifest_sha256"],
        "artifact_hash_matches_experiment": sha256(artifact_path) == stored_experiment["artifact_sha256"],
        "all_metrics_reproduced": all(item["matches"] for item in metric_checks.values()),
    }
    result = {
        "verification_version": "1.0.0",
        "purpose": "read-only Phase 1 reproduction; no fitting, calibration, threshold tuning, or model selection",
        "source_counts": source_counts,
        "filtered_records": len(filtered),
        "split_counts": {str(key): int(value) for key, value in split_counts.items()},
        "included_partitioned_records": included_count,
        "mapping_pairs": len(mapping),
        "model_artifact_sha256": sha256(artifact_path),
        "split_manifest_sha256": sha256(manifest_path),
        "metric_checks": metric_checks,
        "checks": checks,
        "passed": all(checks.values()),
    }
    output = ROOT / "reports/phase1_reproduction.json"
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()

