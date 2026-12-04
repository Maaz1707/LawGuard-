from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import LogisticRegression


def _logit(probabilities: np.ndarray) -> np.ndarray:
    clipped = np.clip(probabilities, 1e-6, 1 - 1e-6)
    return np.log(clipped / (1 - clipped))


@dataclass
class LabelCalibrator:
    mode: str
    model: LogisticRegression | None
    positive_count: int
    negative_count: int


class PerLabelPlattCalibrator:
    """Independent sigmoid calibration fitted only on the calibration-fit subset."""

    def __init__(self, minimum_class_examples: int = 20, seed: int = 42):
        self.minimum_class_examples = minimum_class_examples
        self.seed = seed
        self.calibrators: list[LabelCalibrator] = []

    def fit(self, probabilities: np.ndarray, labels: np.ndarray) -> "PerLabelPlattCalibrator":
        if probabilities.shape != labels.shape:
            raise ValueError("probability and label matrices must have identical shape")
        self.calibrators = []
        features = _logit(probabilities)
        for index in range(labels.shape[1]):
            target = labels[:, index].astype(int)
            positive = int(target.sum())
            negative = int(len(target) - positive)
            if min(positive, negative) < self.minimum_class_examples:
                self.calibrators.append(LabelCalibrator("identity-insufficient-support", None, positive, negative))
                continue
            model = LogisticRegression(random_state=self.seed, solver="lbfgs", max_iter=500)
            model.fit(features[:, [index]], target)
            self.calibrators.append(LabelCalibrator("platt", model, positive, negative))
        return self

    def predict_proba(self, probabilities: np.ndarray) -> np.ndarray:
        if not self.calibrators:
            raise RuntimeError("calibrator is not fitted")
        if probabilities.shape[1] != len(self.calibrators):
            raise ValueError("label dimension differs from fitted calibrator")
        calibrated = np.asarray(probabilities, dtype=float).copy()
        features = _logit(probabilities)
        for index, item in enumerate(self.calibrators):
            if item.model is not None:
                calibrated[:, index] = item.model.predict_proba(features[:, [index]])[:, 1]
        return np.clip(calibrated, 0, 1)

    def metadata(self) -> list[dict[str, int | str]]:
        return [
            {
                "mode": item.mode,
                "positive_count": item.positive_count,
                "negative_count": item.negative_count,
            }
            for item in self.calibrators
        ]

