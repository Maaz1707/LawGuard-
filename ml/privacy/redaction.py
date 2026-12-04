from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    entity_type: str
    start: int
    end: int
    text: str

    def safe_dict(self) -> dict[str, str | int]:
        return {
            "entity_type": self.entity_type,
            "start": self.start,
            "end": self.end,
            "text_sha256": hashlib.sha256(self.text.encode("utf-8")).hexdigest(),
        }


class PrivacyRedactor:
    """Deterministic high-precision Indian legal-text PII redactor.

    The rules intentionally do not claim complete de-identification. The release gate
    remains closed until a qualified human privacy review is recorded.
    """

    PATTERNS = [
        ("EMAIL", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)),
        ("AADHAAR_LIKE", re.compile(r"(?<!\d)\d{4}[ -]\d{4}[ -]\d{4}(?!\d)")),
        ("PAN_LIKE", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
        ("PASSPORT_LIKE", re.compile(r"\b[A-Z][1-9]\d{6}\b")),
        ("VOTER_ID_LIKE", re.compile(r"\b[A-Z]{3}\d{7}\b")),
        ("INDIAN_MOBILE", re.compile(r"(?<!\d)(?:\+?91[-\s]?)?[6-9]\d{9}(?!\d)")),
        ("BANK_ACCOUNT_CONTEXT", re.compile(r"(?i)\b(?:account|a/c)\s*(?:number|no\.?|#)?\s*[:\-]?\s*\d{9,18}\b")),
        ("PINCODE_CONTEXT", re.compile(r"(?i)\b(?:pin|postal\s+code)\s*[:\-]?\s*[1-9]\d{5}\b")),
        (
            "PERSON_TITLE",
            re.compile(
                r"\b(?:Mr|Mrs|Ms|Miss|Smt|Shri|Sri|Dr)\.?\s+"
                r"[A-Z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+){0,3}\b"
            ),
        ),
        (
            "RELATION_PERSON",
            re.compile(
                r"(?i)\b(?:son|daughter|wife|husband)\s+of\s+"
                r"[A-Z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+){0,3}\b"
            ),
        ),
        (
            "ADDRESS_CONTEXT",
            re.compile(
                r"(?i)\b(?:residing\s+at|resident\s+of|address\s*[:\-])\s*"
                r"[^\n.;]{5,160}"
            ),
        ),
    ]
    PLACEHOLDER_RE = re.compile(r"\[REDACTED_[A-Z_]+\]")

    def detect(self, text: str) -> list[Finding]:
        protected = [match.span() for match in self.PLACEHOLDER_RE.finditer(text)]
        candidates: list[Finding] = []
        for entity_type, pattern in self.PATTERNS:
            for match in pattern.finditer(text):
                if any(match.start() < end and match.end() > start for start, end in protected):
                    continue
                candidates.append(Finding(entity_type, match.start(), match.end(), match.group(0)))
        # Prefer earlier, longer, higher-priority matches and remove overlaps.
        candidates.sort(key=lambda item: (item.start, -(item.end - item.start)))
        accepted: list[Finding] = []
        for candidate in candidates:
            if any(candidate.start < item.end and candidate.end > item.start for item in accepted):
                continue
            accepted.append(candidate)
        return sorted(accepted, key=lambda item: item.start)

    def redact(self, text: str) -> tuple[str, list[Finding]]:
        findings = self.detect(text)
        redacted = text
        for finding in reversed(findings):
            placeholder = f"[REDACTED_{finding.entity_type}]"
            redacted = redacted[: finding.start] + placeholder + redacted[finding.end :]
        return redacted, findings

