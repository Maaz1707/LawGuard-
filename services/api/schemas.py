from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class AnalyzeRequest(BaseModel):
    narrative: str = Field(min_length=20, max_length=100_000)
    event_date: date | None = None
    language: str = Field(default="en", min_length=2, max_length=20)
    verified_facts: dict[str, bool] = Field(default_factory=dict)
    fact_verifier_id: str | None = Field(default=None, max_length=100)

    @field_validator("narrative")
    @classmethod
    def meaningful_narrative(cls, value: str) -> str:
        if len(value.split()) < 4:
            raise ValueError("narrative must contain at least four words")
        return value

    @model_validator(mode="after")
    def verified_facts_require_named_verifier(self):
        if self.verified_facts and not self.fact_verifier_id:
            raise ValueError("verified facts require a fact_verifier_id")
        return self


class MappingReviewRequest(BaseModel):
    ipc_section: str = Field(pattern=r"^\d+[A-Z]?$", max_length=10)
    bns_section: str = Field(pattern=r"^\d+[A-Z]?$", max_length=10)
    status: Literal["in_review", "needs_revision", "rejected", "legally_validated"]
    reviewer_id: str = Field(min_length=1, max_length=100)
    evidence_reference: str = Field(min_length=5, max_length=1000)
    notes: str = Field(default="", max_length=5000)


class AnnotationReviewRequest(BaseModel):
    record_id: str = Field(min_length=1, max_length=200)
    status: Literal["in_review", "needs_revision", "rejected", "reviewed"]
    reviewer_id: str = Field(min_length=1, max_length=100)
    statutory_conditions: list[str] = Field(default_factory=list, max_length=100)
    missing_information: list[str] = Field(default_factory=list, max_length=100)
    clarification_questions: list[str] = Field(default_factory=list, max_length=100)
    contradictions: list[str] = Field(default_factory=list, max_length=100)
    candidate_bns_decisions: dict[str, str] = Field(default_factory=dict)
    source_references: list[str] = Field(default_factory=list, max_length=100)
    notes: str = Field(default="", max_length=10_000)


class ErrorResponse(BaseModel):
    detail: str

