from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from ml.inference.base import InferenceBackend
from ml.privacy.redaction import PrivacyRedactor
from services.api.knowledge import MappingRepository, StatutoryRuleEngine
from services.api.review_store import ReviewStore


class HybridLegalService:
    def __init__(
        self, backend: InferenceBackend, mappings: MappingRepository,
        rules: StatutoryRuleEngine, reviews: ReviewStore, max_predictions: int = 10,
    ):
        self.backend = backend
        self.mappings = mappings
        self.rules = rules
        self.reviews = reviews
        self.max_predictions = max_predictions
        self.redactor = PrivacyRedactor()

    def analyze(
        self, narrative: str, event_date: str | None = None,
        verified_facts: dict[str, bool] | None = None,
    ) -> dict[str, Any]:
        redacted, privacy_findings = self.redactor.redact(narrative)
        result = self.backend.predict([redacted], explain=True)[0]
        predicted = sorted(
            [item for item in result.predictions if item.predicted],
            key=lambda item: item.calibrated_probability,
            reverse=True,
        )[: self.max_predictions]
        ipc_predictions = []
        candidate_mappings = []
        reviewed_recommendations = []
        missing_information = []
        clarification_questions = []
        contradictions = []
        if not event_date:
            missing_information.append("event_date")
            clarification_questions.append("When did the described events occur?")
        for item in predicted:
            ipc_predictions.append({
                "ipc_label": item.label,
                "raw_model_probability": item.raw_probability,
                "calibrated_probability": item.calibrated_probability,
                "phase1_validation_threshold": item.decision_threshold,
                "uncertainty_state": item.uncertainty_state,
                "prediction_status": "IPC model prediction requiring human review",
                "evidence": [evidence.__dict__ for evidence in item.evidence],
            })
            for mapping in self.mappings.candidates(item.label):
                evaluation = self.rules.evaluate(mapping["bns_section"], verified_facts)
                candidate = {
                    **mapping,
                    "source_ipc_prediction": item.label,
                    "statutory_evaluation": evaluation,
                    "legal_effect": "candidate correspondence only; not a validated recommendation",
                }
                candidate_mappings.append(candidate)
                missing_information.extend(evaluation["missing_information"])
                clarification_questions.extend(evaluation["clarification_questions"])
                contradictions.extend(evaluation["contradictions"])
                if (
                    mapping["human_review_status"] == "legally_validated"
                    and evaluation["conditions_available"]
                    and evaluation["all_conditions_satisfied"]
                ):
                    reviewed_recommendations.append({
                        "bns_section": mapping["bns_section"],
                        "status": "legally_reviewed recommendation",
                        "review": mapping["review"],
                        "source_reference": mapping["source_reference"],
                    })
        return {
            "analysis_id": str(uuid.uuid4()),
            "model": {"model_id": result.model_id, "target_legal_code": result.target_legal_code},
            "privacy": {
                "input_redacted_before_inference": bool(privacy_findings),
                "finding_types": sorted({item.entity_type for item in privacy_findings}),
                "finding_count": len(privacy_findings),
                "raw_narrative_persisted": False,
            },
            "ipc_model_predictions": ipc_predictions,
            "candidate_bns_mappings": candidate_mappings,
            "legally_reviewed_bns_recommendations": reviewed_recommendations,
            "missing_information": sorted(set(missing_information)),
            "clarification_questions": sorted(set(clarification_questions)),
            "contradictions": sorted(set(contradictions)),
            "supervision": {
                "human_review_required": True,
                "mapping_candidates_are_legal_ground_truth": False,
                "legal_advice": False,
            },
        }

