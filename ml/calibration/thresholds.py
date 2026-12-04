from __future__ import annotations

import numpy as np
from sklearn.metrics import f1_score


def select_per_label_thresholds(
    y_true: np.ndarray, scores: np.ndarray, grid: list[float]
) -> np.ndarray:
    """Select thresholds on validation data only, with deterministic tie-breaking."""
    thresholds = np.full(y_true.shape[1], 0.5, dtype=float)
    for index in range(y_true.shape[1]):
        if y_true[:, index].sum() == 0:
            thresholds[index] = 1.0
            continue
        candidates = []
        for threshold in grid:
            score = f1_score(y_true[:, index], scores[:, index] >= threshold, zero_division=0)
            candidates.append((score, -abs(threshold - 0.5), threshold))
        thresholds[index] = max(candidates)[2]
    return thresholds

