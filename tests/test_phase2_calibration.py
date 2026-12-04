import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml.calibration.conformal import LabelConditionalConformal, finite_sample_quantile


def test_original_split_manifest_is_unchanged_and_test_is_unused_for_fit():
    summary = json.loads(Path("datasets/processed/calibration_protocol_summary.json").read_text())
    assert summary["original_manifest_unchanged"] is True
    assert summary["test_records_used"] == 0
    assert summary["group_crossing_violations"] == 0
    assert summary["source_calibration_records"] == 4541
    assert sum(summary["roles"].values()) == 4541


def test_calibration_roles_are_group_disjoint_and_exclude_test():
    calibration = pd.read_csv("datasets/processed/calibration_fit_manifest.csv", dtype=str)
    split = pd.read_csv("datasets/processed/split_manifest.csv", dtype=str).fillna("")
    assert calibration.groupby("leakage_group").calibration_role.nunique().max() == 1
    test_ids = set(split.loc[split.split == "test", "record_id"])
    assert not test_ids.intersection(calibration.record_id)


def test_calibrated_artifact_is_ipc_scoped_and_references_frozen_model():
    artifact = joblib.load("artifacts/tfidf_logreg_calibrated/calibration.joblib")
    assert artifact["target_legal_code"] == "IPC"
    assert "not a BNS classifier" in artifact["bns_status"]
    assert len(artifact["classes"]) == 50
    assert len(artifact["platt_calibrator"].calibrators) == 50
    assert len(artifact["conformal"].thresholds) == 50
    digest = hashlib.sha256(Path("artifacts/tfidf_logreg/model.joblib").read_bytes()).hexdigest()
    assert artifact["base_artifact_sha256"] == digest


def test_conformal_quantile_and_states_are_deterministic():
    assert finite_sample_quantile(np.array([0.1, 0.2, 0.3, 0.4]), 0.25) == 0.4
    probabilities = np.array([[0.9], [0.8], [0.2], [0.1], [0.85], [0.15]])
    labels = np.array([[1], [1], [0], [0], [1], [0]])
    model = LabelConditionalConformal(alpha=0.2, minimum_class_examples=2).fit(probabilities, labels)
    states = model.states(np.array([[0.95], [0.05]]))
    assert states.shape == (2, 1)
    assert states[0, 0] in {"included", "uncertain"}
    assert states[1, 0] in {"excluded", "uncertain"}


def test_calibration_improved_probability_metrics_on_frozen_test():
    report = json.loads(Path("reports/phase2_hybrid_evaluation.json").read_text())
    quality = report["probability_quality"]
    assert quality["calibrated_brier"] < quality["raw_brier"]
    assert quality["calibrated_ece_15_bins"] < quality["raw_ece_15_bins"]
    assert report["target"].startswith("IPC")

