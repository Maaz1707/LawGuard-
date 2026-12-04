from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SourceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    text: list[str]
    labels: list[str]

    @field_validator("id")
    @classmethod
    def nonempty_id(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("empty record id")
        return value

    @field_validator("text")
    @classmethod
    def nonempty_text(cls, value: list[str]) -> list[str]:
        if not value or not any(part.strip() for part in value):
            raise ValueError("empty narrative")
        return value

    @field_validator("labels")
    @classmethod
    def nonempty_labels(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("record has no labels")
        return value


class LawGuardRecord(BaseModel):
    record_id: str
    source_dataset: str
    source_partition: Literal["train", "dev", "test"]
    narrative: str
    language: str
    original_ipc_labels: list[str]
    selected_ipc_labels: list[str]
    candidate_bns_labels: list[str]
    mapping_status: Literal["fully_mapped", "partially_mapped", "unmapped"]
    exact_duplicate_group: str
    near_duplicate_group: str | None = None
    privacy_flags: list[str] = Field(default_factory=list)
    synthetic: bool = False


class BenchmarkAnnotation(BaseModel):
    schema_version: Literal["1.0.0"] = "1.0.0"
    record_id: str
    narrative: str
    language: str
    event_date: date | None = None
    source_type: Literal["source", "synthetic", "counterfactual", "translation"]
    original_ipc_labels: list[str]
    candidate_bns_labels: list[str]
    statutory_conditions: list[str]
    missing_information: list[str]
    clarification_questions: list[str]
    contradictions: list[str]
    source_references: list[str]
    annotation_status: Literal["unannotated", "in_review", "needs_revision", "reviewed"]
    reviewer_identifier: str | None = None
    dataset_version: str

    @model_validator(mode="after")
    def reviewed_requires_reviewer(self):
        if self.annotation_status == "reviewed" and not self.reviewer_identifier:
            raise ValueError("reviewed annotations require a reviewer identifier")
        return self

