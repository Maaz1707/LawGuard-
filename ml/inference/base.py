from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True)
class FeatureEvidence:
    term: str
    contribution: float
    evidence_type: str = "linear_feature_contribution"


@dataclass(frozen=True)
class LabelPrediction:
    label: str
    raw_probability: float
    calibrated_probability: float
    decision_threshold: float
    predicted: bool
    uncertainty_state: str
    evidence: list[FeatureEvidence] = field(default_factory=list)


@dataclass(frozen=True)
class BackendResult:
    model_id: str
    target_legal_code: str
    predictions: list[LabelPrediction]


class InferenceBackend(ABC):
    """Model-agnostic contract for conventional and transformer classifiers."""

    @property
    @abstractmethod
    def model_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def predict(self, texts: list[str], explain: bool = True) -> list[BackendResult]:
        raise NotImplementedError

