from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime


DATE_RE = re.compile(
    r"\b(?:on\s+)?(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}-\d{2}-\d{2}|"
    r"\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})\b",
    re.I,
)
PERSON_RE = re.compile(r"\b(?:Mr|Mrs|Ms|Smt|Shri|Sri|Dr)\.?\s+[A-Z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+){0,3}\b")
ORG_RE = re.compile(r"\b[A-Z][A-Za-z& ]{2,50}\s+(?:Ltd|Limited|Company|Bank|Police|Department|Authority)\b")
LOCATION_RE = re.compile(r"(?i)\b(?:at|in|near)\s+([A-Z][A-Za-z0-9 ,.'\-]{2,80})")
RELATION_RE = re.compile(r"(?i)\b(son|daughter|wife|husband|employee|employer|neighbour)\s+of\s+([A-Z][A-Za-z'\- ]{2,80})")
ACTION_WORDS = ["assaulted", "threatened", "took", "stole", "deceived", "forged", "entered", "demanded", "injured", "killed", "harassed"]


def span(text: str, start: int, end: int) -> dict:
    return {"start": start, "end": end, "text": text[start:end]}


class AllegationExtractor:
    def extract(self, text: str, source_document_id: str = "narrative") -> dict:
        entities, dates, locations, relationships, actions = [], [], [], [], []
        for match in PERSON_RE.finditer(text):
            entities.append({"type": "PERSON", "alleged_role": "UNKNOWN", "span": span(text, *match.span()), "source_document_id": source_document_id})
        for match in ORG_RE.finditer(text):
            entities.append({"type": "ORGANISATION", "alleged_role": "UNKNOWN", "span": span(text, *match.span()), "source_document_id": source_document_id})
        for match in DATE_RE.finditer(text):
            value = match.group(1)
            parsed = None
            for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%d %B %Y"]:
                try:
                    parsed = datetime.strptime(value, fmt).date().isoformat(); break
                except ValueError:
                    continue
            dates.append({"value": parsed, "raw": value, "span": span(text, *match.span()), "source_document_id": source_document_id})
        for match in LOCATION_RE.finditer(text):
            locations.append({"value": match.group(1).strip(), "span": span(text, *match.span(1)), "source_document_id": source_document_id})
        for match in RELATION_RE.finditer(text):
            relationships.append({"type": match.group(1).upper(), "object": match.group(2).strip(), "span": span(text, *match.span()), "source_document_id": source_document_id})
        for word in ACTION_WORDS:
            for match in re.finditer(rf"\b{re.escape(word)}\b", text, re.I):
                actions.append({"lemma": word, "status": "ALLEGED", "span": span(text, *match.span()), "source_document_id": source_document_id})
        sentences = [item.strip() for item in re.split(r"(?<=[.!?])\s+", text) if item.strip()]
        events = []
        offset = 0
        for index, sentence in enumerate(sentences):
            start = text.find(sentence, offset); end = start + len(sentence); offset = end
            sentence_actions = [item for item in actions if start <= item["span"]["start"] < end]
            if sentence_actions or DATE_RE.search(sentence):
                events.append({"event_id": f"event-{index+1}", "status": "ALLEGED", "span": span(text, start, end), "actions": sentence_actions, "date_mentions": [item for item in dates if start <= item["span"]["start"] < end]})
        return {
            "schema_version": "1.0.0", "source_document_id": source_document_id,
            "entities": entities, "actions": actions, "dates": dates, "locations": locations,
            "relationships": relationships, "events": events,
            "missing_information": [name for name, values in [("event_date", dates), ("location", locations), ("alleged_action", actions)] if not values],
            "claim_boundary": "all extracted items are allegations or mentions, not established facts",
        }

