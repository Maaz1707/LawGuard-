from __future__ import annotations

from enum import Enum


class Decision(str, Enum):
    CANDIDATE_FOR_REVIEW = "CANDIDATE_FOR_REVIEW"
    REQUEST_CLARIFICATION = "REQUEST_CLARIFICATION"
    ABSTAIN = "ABSTAIN"
    QUALIFIED_REVIEW_REQUIRED = "QUALIFIED_REVIEW_REQUIRED"


def decide(
    predictions: list[dict], missing_information: list[str], mapping_candidates: list[dict],
    statutory_conditions_available: bool, source_available: bool, language_supported: bool,
) -> dict:
    reasons = []
    if not language_supported:
        return {"decision": Decision.ABSTAIN.value, "reasons": ["input language is unsupported by the serving IPC classifier"]}
    if not source_available:
        return {"decision": Decision.ABSTAIN.value, "reasons": ["authoritative source evidence is unavailable"]}
    if not predictions:
        reasons.append("no label crossed the frozen validation threshold")
    uncertain = [item for item in predictions if item.get("uncertainty_state") in {"uncertain", "abstain-conflict"}]
    if missing_information:
        reasons.append("material information is missing")
    if uncertain:
        reasons.append("one or more model outputs are conformally uncertain")
    if not predictions:
        decision = Decision.ABSTAIN
    elif missing_information or uncertain:
        decision = Decision.REQUEST_CLARIFICATION
    elif any(item.get("human_review_status") != "legally_validated" for item in mapping_candidates) or not statutory_conditions_available:
        reasons.append("mapping or statutory conditions lack qualified legal validation")
        decision = Decision.QUALIFIED_REVIEW_REQUIRED
    else:
        decision = Decision.CANDIDATE_FOR_REVIEW
    return {"decision": decision.value, "reasons": reasons}

