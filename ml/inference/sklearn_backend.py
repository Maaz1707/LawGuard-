from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np

from ml.inference.base import BackendResult, FeatureEvidence, InferenceBackend, LabelPrediction


class SklearnTfidfBackend(InferenceBackend):
    def __init__(self, base_artifact: Path, calibration_artifact: Path):
        self.base_artifact_path = Path(base_artifact)
        self.calibration_artifact_path = Path(calibration_artifact)
        self.base = joblib.load(self.base_artifact_path)
        self.calibration = joblib.load(self.calibration_artifact_path)
        if self.base["target_legal_code"] != "IPC" or self.calibration["target_legal_code"] != "IPC":
            raise ValueError("LawGuard Phase 2 baseline backend must target IPC")
        if list(self.base["classes"]) != list(self.calibration["classes"]):
            raise ValueError("base and calibration label order differs")
        self._feature_names = self.base["vectorizer"].get_feature_names_out()

    @property
    def model_id(self) -> str:
        return "tfidf_logreg_phase1+platt_conformal_v1"

    def _evidence(self, matrix_row, label_index: int, limit: int = 5) -> list[FeatureEvidence]:
        classifier = self.base["classifier"].estimators_[label_index]
        coefficients = classifier.coef_[0]
        contributions = matrix_row.data * coefficients[matrix_row.indices]
        positive = np.flatnonzero(contributions > 0)
        if not len(positive):
            return []
        order = positive[np.argsort(contributions[positive])[::-1][:limit]]
        return [
            FeatureEvidence(
                term=str(self._feature_names[matrix_row.indices[position]]),
                contribution=float(contributions[position]),
            )
            for position in order
        ]

    def predict(self, texts: list[str], explain: bool = True) -> list[BackendResult]:
        matrix = self.base["vectorizer"].transform(texts)
        raw = np.asarray(self.base["classifier"].predict_proba(matrix))
        calibrated = self.calibration["platt_calibrator"].predict_proba(raw)
        states = self.calibration["conformal"].states(calibrated)
        thresholds = np.asarray(self.base["thresholds"], dtype=float)
        classes = list(self.base["classes"])
        results = []
        for row_index in range(len(texts)):
            predictions = []
            for label_index, label in enumerate(classes):
                predicted = bool(raw[row_index, label_index] >= thresholds[label_index])
                evidence = (
                    self._evidence(matrix.getrow(row_index), label_index)
                    if explain and predicted else []
                )
                predictions.append(
                    LabelPrediction(
                        label=label,
                        raw_probability=float(raw[row_index, label_index]),
                        calibrated_probability=float(calibrated[row_index, label_index]),
                        decision_threshold=float(thresholds[label_index]),
                        predicted=predicted,
                        uncertainty_state=str(states[row_index, label_index]),
                        evidence=evidence,
                    )
                )
            results.append(BackendResult(self.model_id, "IPC", predictions))
        return results

