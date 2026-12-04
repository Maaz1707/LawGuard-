from __future__ import annotations

from collections import defaultdict


class ContradictionDetector:
    def detect(self, extracted_documents: list[dict]) -> list[dict]:
        contradictions = []
        date_sources = defaultdict(list)
        for document in extracted_documents:
            for event in document.get("events", []):
                actions = tuple(sorted(item["lemma"] for item in event.get("actions", []))) or ("unspecified-event",)
                for mention in event.get("date_mentions", []):
                    if mention.get("value"):
                        date_sources[actions].append((mention["value"], mention["span"], document["source_document_id"]))
        for event_key, mentions in date_sources.items():
            values = {item[0] for item in mentions}
            if len(values) > 1:
                contradictions.append({
                    "type": "CONFLICTING_EVENT_DATES", "event_key": list(event_key),
                    "mentions": [{"value": value, "span": span, "source_document_id": source} for value, span, source in mentions],
                    "explanation": "Different dates are associated with similar alleged actions. The system does not decide which account is true.",
                    "truth_determination": "not_determined",
                    "review_requirement": "QUALIFIED_REVIEW_REQUIRED",
                })
        return contradictions

