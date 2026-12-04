#!/usr/bin/env python3
"""Fit Platt calibrators and split-conformal thresholds without reading test rows."""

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
from ml.calibration.conformal import LabelConditionalConformal
from ml.calibration.metrics import expected_calibration_error, multilabel_brier
from ml.calibration.platt import PerLabelPlattCalibrator


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    config_path = ROOT / "configs/phase2.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    base_path = ROOT / config["base_artifact"]
    bundle = joblib.load(base_path)
    calibration_manifest = pd.read_csv(ROOT / config["calibration_manifest"], dtype=str).fillna("")
    # The fit program intentionally reads only IDs assigned to the calibration partition.
    ids = set(calibration_manifest.record_id)
    chunks = []
    for chunk in pd.read_csv(
        ROOT / config["processed_dataset"],
        usecols=["record_id", "narrative", "selected_ipc_labels"],
        dtype=str,
        chunksize=2000,
    ):
        selected = chunk[chunk.record_id.isin(ids)]
        if len(selected):
            chunks.append(selected)
    data = pd.concat(chunks, ignore_index=True).merge(calibration_manifest, on="record_id", validate="one_to_one")
    if len(data) != len(calibration_manifest):
        raise RuntimeError("calibration manifest and processed records do not match")
    classes = list(bundle["classes"])
    mlb = MultiLabelBinarizer(classes=classes)
    mlb.fit([classes])

    by_role = {role: data[data.calibration_role == role] for role in ["probability_calibration", "conformal_fit"]}
    matrices = {role: bundle["vectorizer"].transform(frame.narrative) for role, frame in by_role.items()}
    raw_scores = {role: bundle["classifier"].predict_proba(matrices[role]) for role in by_role}
    labels = {
        role: mlb.transform(frame.selected_ipc_labels.map(json.loads)) for role, frame in by_role.items()
    }
    calibrator = PerLabelPlattCalibrator(
        minimum_class_examples=int(config["minimum_class_examples"]), seed=int(config["seed"])
    ).fit(raw_scores["probability_calibration"], labels["probability_calibration"])
    conformal_scores = calibrator.predict_proba(raw_scores["conformal_fit"])
    conformal = LabelConditionalConformal(
        alpha=float(config["conformal_alpha"]),
        minimum_class_examples=int(config["minimum_class_examples"]),
    ).fit(conformal_scores, labels["conformal_fit"])

    output = ROOT / config["calibrated_artifact"]
    output.parent.mkdir(parents=True, exist_ok=True)
    artifact = {
        "artifact_version": "1.0.0",
        "base_model_name": bundle["model_name"],
        "base_artifact_path": config["base_artifact"],
        "base_artifact_sha256": sha256(base_path),
        "classes": classes,
        "platt_calibrator": calibrator,
        "conformal": conformal,
        "phase1_thresholds": list(bundle["thresholds"]),
        "target_legal_code": "IPC",
        "bns_status": "candidate correspondence only; not a BNS classifier",
    }
    joblib.dump(artifact, output, compress=3)
    states = conformal.states(conformal_scores)
    positive_plausible, negative_plausible = conformal.plausibility(conformal_scores)
    report = {
        "artifact_version": "1.0.0",
        "fit_roles": {key: len(value) for key, value in by_role.items()},
        "test_records_read_or_used": 0,
        "base_artifact_sha256": sha256(base_path),
        "calibration_manifest_sha256": sha256(ROOT / config["calibration_manifest"]),
        "raw_conformal_holdout_brier": multilabel_brier(labels["conformal_fit"], raw_scores["conformal_fit"]),
        "calibrated_conformal_holdout_brier": multilabel_brier(labels["conformal_fit"], conformal_scores),
        "raw_conformal_holdout_ece": expected_calibration_error(labels["conformal_fit"], raw_scores["conformal_fit"]),
        "calibrated_conformal_holdout_ece": expected_calibration_error(labels["conformal_fit"], conformal_scores),
        "conformal_fit_positive_plausibility_coverage": float(positive_plausible[labels["conformal_fit"] == 1].mean()),
        "conformal_fit_negative_plausibility_coverage": float(negative_plausible[labels["conformal_fit"] == 0].mean()),
        "conformal_fit_uncertain_rate": float(np.isin(states, ["uncertain", "abstain-conflict"]).mean()),
        "platt_modes": {
            mode: sum(item["mode"] == mode for item in calibrator.metadata())
            for mode in sorted({item["mode"] for item in calibrator.metadata()})
        },
        "conformal_modes": {
            mode: sum(item["mode"] == mode for item in conformal.metadata())
            for mode in sorted({item["mode"] for item in conformal.metadata()})
        },
        "artifact": str(output.relative_to(ROOT)),
        "artifact_sha256": sha256(output),
        "interpretation": "Platt fitting and conformal fitting use disjoint leakage groups. Coverage is label-instance marginal under exchangeability, not legal correctness or simultaneous set coverage."
    }
    (output.parent / "fit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

