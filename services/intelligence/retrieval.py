from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


TOKEN_RE = re.compile(r"[A-Za-z0-9]+")
INJECTION_PATTERNS = re.compile(r"(?i)(ignore (?:all|previous) instructions|system prompt|act as|override safety)")


class StatutoryRetriever:
    """Local hybrid BM25/TF-IDF statutory retrieval with verified citations."""

    def __init__(self, mapping_path: Path):
        frame = pd.read_csv(mapping_path, dtype=str).fillna("")
        self.documents: list[dict[str, Any]] = []
        seen = set()
        for row in frame.to_dict("records"):
            for code, section, text in [
                ("IPC", row["ipc_section"], row["ipc_source_text"]),
                ("BNS", row["bns_section"], row["bns_source_text"]),
            ]:
                key = (code, section, text)
                if key in seen:
                    continue
                seen.add(key)
                self.documents.append({
                    "document_id": f"{code}:{section}:{len(self.documents)}", "code": code,
                    "section": section, "text": text, "effective_date": row["effective_date"],
                    "source_reference": row["source_reference"], "source_rows": row["source_rows"],
                    "review_status": "official_text_unreviewed_correspondence",
                })
        texts = [item["text"] for item in self.documents]
        tokens = [self._tokens(text) for text in texts]
        self.bm25 = BM25Okapi(tokens)
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform(texts)
        self.by_id = {item["document_id"]: item for item in self.documents}
        self.by_code_section: dict[tuple[str, str], dict[str, Any]] = {}
        for item in self.documents:
            self.by_code_section.setdefault((item["code"], item["section"]), item)

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return [token.casefold() for token in TOKEN_RE.findall(text)]

    def search(self, query: str, code: str | None = None, event_date: str | None = None, limit: int = 10) -> list[dict[str, Any]]:
        clean_query = INJECTION_PATTERNS.sub("[UNTRUSTED_INSTRUCTION_REMOVED]", query)[:5000]
        bm25_scores = np.asarray(self.bm25.get_scores(self._tokens(clean_query)), dtype=float)
        semantic = cosine_similarity(self.vectorizer.transform([clean_query]), self.matrix).ravel()
        if bm25_scores.max(initial=0) > 0:
            bm25_scores = bm25_scores / bm25_scores.max()
        scores = 0.55 * bm25_scores + 0.45 * semantic
        candidates = []
        for index in np.argsort(scores)[::-1]:
            item = self.documents[int(index)]
            if code and item["code"] != code.upper():
                continue
            if scores[index] <= 0:
                continue
            candidates.append({**item, "hybrid_score": float(scores[index]), "event_date_filter": event_date})
            if len(candidates) >= limit:
                break
        return candidates

    def verify_citation(self, document_id: str, source_reference: str) -> bool:
        item = self.by_id.get(document_id)
        return bool(item and item["source_reference"] == source_reference)

    def get_provision(self, code: str, section: str) -> dict[str, Any] | None:
        """Return an exact locally indexed provision with its original provenance."""
        item = self.by_code_section.get((code.upper(), section.upper()))
        return dict(item) if item else None

    def deterministic_explanation(self, result: dict[str, Any]) -> str:
        return (
            f"{result['code']} section {result['section']} was retrieved from the locally indexed official-source record "
            f"at {result['source_reference']}. Retrieval similarity is not legal applicability or equivalence."
        )

