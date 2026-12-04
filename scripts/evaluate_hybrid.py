#!/usr/bin/env python3
"""One-shot frozen-test comparison after Phase 2 calibration is fully specified."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, hamming_loss, precision_score, recall_score
from sklearn.preprocessing import MultiLabelBinarizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.calibration.metrics import expected_calibration_error, multilabel_brier
from ml.evaluation.metrics import multilabel_metrics


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def binary_metrics(labels: np.ndarray, predictions: np.ndarray) -> dict[str, float]:
    return {
        "micro_f1": float(f1_score(labels, predictions, average="micro", zero_division=0)),
        "macro_f1": float(f1_score(labels, predictions, average="macro", zero_division=0)),
        "micro_precision": float(precision_score(labels, predictions, average="micro", zero_division=0)),
        "micro_recall": float(recall_score(labels, predictions, average="micro", zero_division=0)),
        "hamming_loss": float(hamming_loss(labels, predictions)),
        "exact_match_ratio": float(accuracy_score(labels, predictions)),
    }


def main() -> None:
    config_path = ROOT / "configs/phase2.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    base_path = ROOT / config["base_artifact"]
    calibrated_path = ROOT / config["calibrated_artifact"]
    base = joblib.load(base_path)
    calibration = joblib.load(calibrated_path)
    split = pd.read_csv(ROOT / config["split_manifest"], usecols=["record_id", "split"], dtype=str).fillna("")
    test_ids = set(split.loc[split.split == "test", "record_id"])
    chunks = []
    for chunk in pd.read_csv(
        ROOT / config["processed_dataset"],
        usecols=["record_id", "narrative", "selected_ipc_labels"],
        dtype=str,
        chunksize=2000,
    ):
        selected = chunk[chunk.record_id.isin(test_ids)]
        if len(selected):
            chunks.append(selected)
    test = pd.concat(chunks, ignore_index=True)
    if len(test) != len(test_ids):
        raise RuntimeError("isolated test records do not match the split manifest")
    classes = list(base["classes"])
    mlb = MultiLabelBinarizer(classes=classes)
    mlb.fit([classes])
    labels = mlb.transform(test.selected_ipc_labels.map(json.loads))
    raw_scores = base["classifier"].predict_proba(base["vectorizer"].transform(test.narrative))
    calibrated_scores = calibration["platt_calibrator"].predict_proba(raw_scores)
    thresholds = np.asarray(base["thresholds"], dtype=float)
    base_predictions = raw_scores >= thresholds
    calibrated_frozen_threshold_predictions = calibrated_scores >= thresholds
    states = calibration["conformal"].states(calibrated_scores)
    positive_plausible, negative_plausible = calibration["conformal"].plausibility(calibrated_scores)
    definite_positive = states == "included"
    hybrid_supported_predictions = base_predictions & definite_positive

    report = {
        "evaluation_version": "1.0.0",
        "protocol": "all fitting frozen before isolated test access; no test-based selection or tuning",
        "target": "IPC multi-label classification only; no BNS performance claim",
        "test_records": len(test),
        "test_manifest_sha256": sha256(ROOT / config["split_manifest"]),
        "base_artifact_sha256": sha256(base_path),
        "calibration_artifact_sha256": sha256(calibrated_path),
        "phase2_config_sha256": sha256(config_path),
        "frozen_phase1_baseline": multilabel_metrics(labels, raw_scores, thresholds, classes),
        "calibrated_scores_with_frozen_phase1_thresholds": binary_metrics(
            labels, calibrated_frozen_threshold_predictions
        ),
        "conformal_definite_positive_predictions": binary_metrics(labels, definite_positive),
        "hybrid_baseline_predictions_requiring_definite_conformal_support": binary_metrics(
            labels, hybrid_supported_predictions
        ),
        "probability_quality": {
            "raw_brier": multilabel_brier(labels, raw_scores),
            "calibrated_brier": multilabel_brier(labels, calibrated_scores),
            "raw_ece_15_bins": expected_calibration_error(labels, raw_scores),
            "calibrated_ece_15_bins": expected_calibration_error(labels, calibrated_scores),
        },
        "conformal": {
            "alpha": float(config["conformal_alpha"]),
            "positive_label_instance_plausibility_coverage": float(positive_plausible[labels == 1].mean()),
            "negative_label_instance_plausibility_coverage": float(negative_plausible[labels == 0].mean()),
            "uncertain_or_conflict_rate": float(np.isin(states, ["uncertain", "abstain-conflict"]).mean()),
            "definite_positive_rate": float(definite_positive.mean()),
            "interpretation": "Marginal label-instance coverage under exchangeability; not simultaneous case-level coverage or legal correctness."
        },
        "decision_policy": {
            "api_ipc_prediction": "frozen Phase 1 threshold decision",
            "confidence_display": "Platt-calibrated probability",
            "uncertainty_display": "split-conformal three-way state",
            "bns_handling": "official correspondence candidates only unless separately legally validated",
        },
    }
    output = ROOT / "reports/phase2_hybrid_evaluation.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = {
        "baseline_micro_f1": report["frozen_phase1_baseline"]["micro_f1"],
        "baseline_macro_f1": report["frozen_phase1_baseline"]["macro_f1"],
        "hybrid_selective_micro_f1": report["hybrid_baseline_predictions_requiring_definite_conformal_support"]["micro_f1"],
        "hybrid_selective_precision": report["hybrid_baseline_predictions_requiring_definite_conformal_support"]["micro_precision"],
        "raw_brier": report["probability_quality"]["raw_brier"],
        "calibrated_brier": report["probability_quality"]["calibrated_brier"],
        "raw_ece": report["probability_quality"]["raw_ece_15_bins"],
        "calibrated_ece": report["probability_quality"]["calibrated_ece_15_bins"],
        "positive_coverage": report["conformal"]["positive_label_instance_plausibility_coverage"],
        "negative_coverage": report["conformal"]["negative_label_instance_plausibility_coverage"],
        "uncertain_rate": report["conformal"]["uncertain_or_conflict_rate"],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

