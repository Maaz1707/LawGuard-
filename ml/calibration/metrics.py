from __future__ import annotations

import numpy as np
from sklearn.metrics import brier_score_loss, log_loss


def multilabel_brier(labels: np.ndarray, probabilities: np.ndarray) -> float:
    return float(np.mean((labels - probabilities) ** 2))


def expected_calibration_error(labels: np.ndarray, probabilities: np.ndarray, bins: int = 15) -> float:
    true = labels.ravel()
    predicted = probabilities.ravel()
    edges = np.linspace(0, 1, bins + 1)
    total = len(predicted)
    error = 0.0
    for index in range(bins):
        lower, upper = edges[index], edges[index + 1]
        mask = (predicted >= lower) & (predicted < upper if index < bins - 1 else predicted <= upper)
        if mask.any():
            error += mask.sum() / total * abs(float(true[mask].mean()) - float(predicted[mask].mean()))
    return float(error)

