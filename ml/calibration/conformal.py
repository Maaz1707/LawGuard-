from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def finite_sample_quantile(values: np.ndarray, alpha: float) -> float:
    """Split-conformal quantile using ceil((n+1)(1-alpha))/n and 'higher'."""
    if not len(values):
        raise ValueError("cannot calculate a conformal quantile from no values")
    level = min(1.0, np.ceil((len(values) + 1) * (1 - alpha)) / len(values))
    return float(np.quantile(values, level, method="higher"))


@dataclass
class ConformalThreshold:
    positive_nonconformity_quantile: float
    negative_nonconformity_quantile: float
    positive_count: int
    negative_count: int
    mode: str


class LabelConditionalConformal:
    """Three-way label decisions with label-conditional or pooled fallback thresholds.

    Coverage is marginal for positive/negative label instances under exchangeability. It
    is not a guarantee that an entire multi-label set is simultaneously correct.
    """

    def __init__(self, alpha: float = 0.1, minimum_class_examples: int = 20):
        if not 0 < alpha < 1:
            raise ValueError("alpha must be between zero and one")
        self.alpha = alpha
        self.minimum_class_examples = minimum_class_examples
        self.thresholds: list[ConformalThreshold] = []

    def fit(self, probabilities: np.ndarray, labels: np.ndarray) -> "LabelConditionalConformal":
        positive_pool = 1 - probabilities[labels == 1]
        negative_pool = probabilities[labels == 0]
        pooled_positive = finite_sample_quantile(positive_pool, self.alpha)
        pooled_negative = finite_sample_quantile(negative_pool, self.alpha)
        self.thresholds = []
        for index in range(labels.shape[1]):
            positive_values = 1 - probabilities[labels[:, index] == 1, index]
            negative_values = probabilities[labels[:, index] == 0, index]
            enough = min(len(positive_values), len(negative_values)) >= self.minimum_class_examples
            self.thresholds.append(
                ConformalThreshold(
                    positive_nonconformity_quantile=(
                        finite_sample_quantile(positive_values, self.alpha) if enough else pooled_positive
                    ),
                    negative_nonconformity_quantile=(
                        finite_sample_quantile(negative_values, self.alpha) if enough else pooled_negative
                    ),
                    positive_count=int(len(positive_values)),
                    negative_count=int(len(negative_values)),
                    mode="label-conditional" if enough else "pooled-marginal-fallback",
                )
            )
        return self

    def plausibility(self, probabilities: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        if not self.thresholds:
            raise RuntimeError("conformal model is not fitted")
        positive = np.zeros_like(probabilities, dtype=bool)
        negative = np.zeros_like(probabilities, dtype=bool)
        for index, item in enumerate(self.thresholds):
            positive[:, index] = (1 - probabilities[:, index]) <= item.positive_nonconformity_quantile
            negative[:, index] = probabilities[:, index] <= item.negative_nonconformity_quantile
        return positive, negative

    def states(self, probabilities: np.ndarray) -> np.ndarray:
        positive, negative = self.plausibility(probabilities)
        states = np.full(probabilities.shape, "uncertain", dtype=object)
        states[positive & ~negative] = "included"
        states[negative & ~positive] = "excluded"
        states[~positive & ~negative] = "abstain-conflict"
        return states

    def metadata(self) -> list[dict[str, float | int | str]]:
        return [item.__dict__.copy() for item in self.thresholds]

