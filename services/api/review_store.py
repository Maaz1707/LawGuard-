from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ReviewAuthorizationError(PermissionError):
    pass


class ReviewerRegistry:
    def __init__(self, path: Path):
        self.path = Path(path)
        payload = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {"reviewers": []}
        self.reviewers = {item["reviewer_id"]: item for item in payload.get("reviewers", [])}

    def get(self, reviewer_id: str) -> dict[str, Any] | None:
        reviewer = self.reviewers.get(reviewer_id)
        return reviewer if reviewer and reviewer.get("active", False) else None

    def require(self, reviewer_id: str, capability: str) -> dict[str, Any]:
        reviewer = self.get(reviewer_id)
        if not reviewer:
            raise ReviewAuthorizationError("reviewer is not active in the local qualified-reviewer registry")
        if not reviewer.get(capability, False):
            raise ReviewAuthorizationError(f"reviewer lacks required capability: {capability}")
        if not reviewer.get("qualification_reference"):
            raise ReviewAuthorizationError("reviewer has no qualification reference")
        return reviewer

    @property
    def active_count(self) -> int:
        return sum(bool(item.get("active")) for item in self.reviewers.values())


class ReviewStore:
    MAPPING_STATUSES = {"in_review", "needs_revision", "rejected", "legally_validated"}
    ANNOTATION_STATUSES = {"in_review", "needs_revision", "rejected", "reviewed"}

    def __init__(self, database: Path, registry: ReviewerRegistry):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.registry = registry
        self._initialize()

    def connect(self):
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self.connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS mapping_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ipc_section TEXT NOT NULL,
                    bns_section TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reviewer_id TEXT NOT NULL,
                    evidence_reference TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    reviewed_at TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS annotation_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reviewer_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    reviewed_at TEXT NOT NULL
                )"""
            )

    def submit_mapping_review(
        self, ipc_section: str, bns_section: str, status: str, reviewer_id: str,
        evidence_reference: str, notes: str,
    ) -> dict[str, Any]:
        if status not in self.MAPPING_STATUSES:
            raise ValueError("invalid mapping-review status")
        self.registry.require(reviewer_id, "can_validate_mapping")
        if not evidence_reference.strip():
            raise ValueError("an official evidence reference is required")
        reviewed_at = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO mapping_reviews (ipc_section,bns_section,status,reviewer_id,evidence_reference,notes,reviewed_at) VALUES (?,?,?,?,?,?,?)",
                (ipc_section, bns_section, status, reviewer_id, evidence_reference, notes, reviewed_at),
            )
            review_id = cursor.lastrowid
        return {
            "review_id": review_id, "ipc_section": ipc_section, "bns_section": bns_section,
            "status": status, "reviewer_id": reviewer_id, "evidence_reference": evidence_reference,
            "notes": notes, "reviewed_at": reviewed_at,
        }

    def latest_mapping_review(self, ipc_section: str, bns_section: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM mapping_reviews WHERE ipc_section=? AND bns_section=? ORDER BY id DESC LIMIT 1",
                (ipc_section, bns_section),
            ).fetchone()
        return dict(row) if row else None

    def list_mapping_reviews(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM mapping_reviews ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    def submit_annotation_review(self, record_id: str, status: str, reviewer_id: str, payload: dict[str, Any]):
        if status not in self.ANNOTATION_STATUSES:
            raise ValueError("invalid annotation-review status")
        self.registry.require(reviewer_id, "can_validate_annotation")
        reviewed_at = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO annotation_reviews (record_id,status,reviewer_id,payload_json,reviewed_at) VALUES (?,?,?,?,?)",
                (record_id, status, reviewer_id, json.dumps(payload, ensure_ascii=False), reviewed_at),
            )
            review_id = cursor.lastrowid
        return {"review_id": review_id, "record_id": record_id, "status": status, "reviewer_id": reviewer_id, "reviewed_at": reviewed_at}

    def latest_annotation_review(self, record_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM annotation_reviews WHERE record_id=? ORDER BY id DESC LIMIT 1", (record_id,)
            ).fetchone()
        return dict(row) if row else None

