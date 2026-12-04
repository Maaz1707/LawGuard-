from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from services.api.review_store import ReviewStore


IPC_LABEL_RE = re.compile(r"^Section\s+(\d+[A-Z]?)\s+in\s+The Indian Penal Code$", re.I)


class MappingRepository:
    def __init__(self, path: Path, reviews: ReviewStore):
        self.frame = pd.read_csv(path, dtype=str).fillna("")
        self.reviews = reviews

    def has_pair(self, ipc_section: str, bns_section: str) -> bool:
        return bool(((self.frame.ipc_section == ipc_section) & (self.frame.bns_section == bns_section)).any())

    def candidates(self, ipc_label: str) -> list[dict[str, Any]]:
        match = IPC_LABEL_RE.match(ipc_label)
        if not match:
            return []
        ipc = match.group(1).upper()
        rows = self.frame[self.frame.ipc_section == ipc]
        output = []
        for row in rows.to_dict("records"):
            review = self.reviews.latest_mapping_review(ipc, row["bns_section"])
            human_status = review["status"] if review else "unreviewed"
            output.append({
                "ipc_section": ipc,
                "bns_section": row["bns_section"],
                "mapping_relationship": row["mapping_relationship"],
                "official_correspondence_status": row["legal_review_status"],
                "human_review_status": human_status,
                "presentation_status": (
                    "reviewed_mapping_candidate" if human_status == "legally_validated" else "candidate_only"
                ),
                "source_reference": row["source_reference"],
                "source_rows": row["source_rows"],
                "relevant_changes": row["relevant_changes"],
                "effective_date": row["effective_date"],
                "review": review,
            })
        return output

    def list_candidates(self, offset: int = 0, limit: int = 50) -> dict[str, Any]:
        rows = self.frame.iloc[offset : offset + limit]
        items = []
        for row in rows.to_dict("records"):
            review = self.reviews.latest_mapping_review(row["ipc_section"], row["bns_section"])
            items.append({
                "ipc_section": row["ipc_section"],
                "bns_section": row["bns_section"],
                "mapping_relationship": row["mapping_relationship"],
                "relevant_changes": row["relevant_changes"],
                "source_reference": row["source_reference"],
                "source_rows": row["source_rows"],
                "official_status": row["legal_review_status"],
                "latest_human_review": review,
            })
        return {"total": len(self.frame), "offset": offset, "limit": limit, "records": items}


class StatutoryRuleEngine:
    def __init__(self, path: Path):
        self.payload = json.loads(Path(path).read_text(encoding="utf-8"))
        self.provisions = {str(item["bns_section"]): item for item in self.payload.get("provisions", [])}

    def evaluate(self, bns_section: str, verified_facts: dict[str, bool] | None = None) -> dict[str, Any]:
        provision = self.provisions.get(str(bns_section))
        if not provision or provision.get("legal_review_status") != "legally_validated":
            return {
                "conditions_available": False,
                "all_conditions_satisfied": False,
                "missing_information": ["qualified-reviewer statutory conditions unavailable"],
                "clarification_questions": [],
                "contradictions": [],
            }
        facts = verified_facts or {}
        missing = []
        contradictions = []
        for condition in provision.get("conditions", []):
            key = condition["fact_key"]
            if key not in facts:
                missing.append(key)
            elif facts[key] is False and condition.get("required", True):
                contradictions.append(key)
        return {
            "conditions_available": True,
            "all_conditions_satisfied": not missing and not contradictions,
            "missing_information": missing,
            "clarification_questions": [
                item["clarification_question"] for item in provision.get("conditions", [])
                if item["fact_key"] in missing and item.get("clarification_question")
            ],
            "contradictions": contradictions,
        }

