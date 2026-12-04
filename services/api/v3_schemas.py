from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


Role = Literal["admin", "analyst", "reviewer", "researcher"]


class BootstrapRequest(BaseModel):
    email: str = Field(min_length=5, max_length=320)
    display_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=256)


class LoginRequest(BaseModel):
    email: str
    password: str


class UserCreateRequest(BaseModel):
    email: str
    display_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=256)
    role: Role
    qualification_reference: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def reviewer_requires_qualification(self):
        if self.role == "reviewer" and not self.qualification_reference:
            raise ValueError("reviewers require a qualification reference")
        return self


class CaseCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    narrative: str = Field(min_length=20, max_length=100_000)
    language: str | None = Field(default=None, max_length=20)
    event_date: date | None = None
    filing_date: date | None = None


class CaseUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=300)
    narrative: str | None = Field(default=None, min_length=20, max_length=100_000)
    event_date: date | None = None
    filing_date: date | None = None
    status: Literal["draft", "analysed", "clarification", "submitted_for_review", "closed"] | None = None


class ClarificationResponseRequest(BaseModel):
    question_id: str = Field(min_length=4, max_length=100)
    response: str = Field(min_length=1, max_length=5000)


class RuleCreateRequest(BaseModel):
    bns_section: str = Field(pattern=r"^\d+[A-Z]?$", max_length=20)
    rule: dict
    source_reference: str = Field(min_length=10, max_length=2000)
    effective_from: date | None = None


class RuleReviewRequest(BaseModel):
    status: Literal["needs_revision", "rejected", "legally_validated"]
    evidence_reference: str = Field(min_length=10, max_length=2000)
    notes: str = Field(default="", max_length=10_000)


class CounterfactualCompareRequest(BaseModel):
    original_text: str = Field(min_length=20, max_length=50_000)
    modified_text: str = Field(min_length=20, max_length=50_000)
    changed_information: str = Field(min_length=3, max_length=2000)
    synthetic: bool = True

    @model_validator(mode="after")
    def research_only_synthetic(self):
        if not self.synthetic:
            raise ValueError("this engineering endpoint accepts explicitly synthetic counterfactual stress tests only")
        return self


class MappingReviewRequestV3(BaseModel):
    ipc_section: str = Field(min_length=1, max_length=20)
    bns_section: str = Field(min_length=1, max_length=20)
    status: Literal["needs_revision", "rejected", "legally_validated"]
    evidence_reference: str = Field(min_length=10, max_length=2000)
    notes: str = Field(default="", max_length=10_000)


class BenchmarkReviewRequest(BaseModel):
    record_id: str = Field(min_length=3, max_length=200)
    status: Literal["in_review", "needs_revision", "rejected", "qualified_approved"]
    category: Literal["standard", "multi_label", "ambiguous", "incomplete", "counterfactual", "multilingual"]
    annotation: dict = Field(default_factory=dict)
    evidence_reference: str = Field(min_length=10, max_length=2000)


class CaseReviewRequest(BaseModel):
    analysis_id: str = Field(min_length=36, max_length=36)
    status: Literal["in_review", "needs_information", "reviewed", "rejected"]
    observations: str = Field(min_length=3, max_length=10_000)
    evidence_reference: str = Field(min_length=10, max_length=2000)

