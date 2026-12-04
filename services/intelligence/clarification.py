from __future__ import annotations

import hashlib
from typing import Any


QUESTION_TEMPLATES = {
    "event_date": "What date or date range is alleged for the event?",
    "location": "Where is the event alleged to have occurred?",
    "alleged_action": "What action is alleged, described neutrally and without legal labels?",
    "identity_relationship": "What relationship, if any, is alleged between the people involved?",
}


def rank_questions(gaps: list[dict[str, Any]], already_asked: set[str] | None = None, limit: int = 5) -> list[dict[str, Any]]:
    already_asked = already_asked or set()
    ranked = []
    for gap in gaps:
        key = gap["key"]
        question = gap.get("question") or QUESTION_TEMPLATES.get(key)
        if not question:
            continue
        question_id = hashlib.sha256(f"{key}:{question}".encode()).hexdigest()[:16]
        if question_id in already_asked:
            continue
        priority = (
            4 * int(gap.get("blocks_reviewed_condition", False))
            + 3 * int(gap.get("temporal", False))
            + 2 * int(gap.get("contradiction", False))
            + float(gap.get("uncertainty", 0))
        )
        ranked.append({
            "question_id": question_id, "gap_key": key, "question": question,
            "priority": priority, "method": "transparent weighted gap heuristic",
            "neutrality": "question does not suggest a desired answer",
        })
    return sorted(ranked, key=lambda item: (-item["priority"], item["question_id"]))[:limit]


def stopping_decision(remaining_gaps: list, rounds: int, max_rounds: int = 5) -> dict:
    if not remaining_gaps:
        return {"stop": True, "reason": "no remaining actionable gaps"}
    if rounds >= max_rounds:
        return {"stop": True, "reason": "maximum clarification rounds reached; escalate to human review"}
    return {"stop": False, "reason": "actionable gaps remain"}

