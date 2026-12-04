from datetime import date

import pytest
from pydantic import ValidationError

from ml.common.schemas import BenchmarkAnnotation, SourceRecord


def test_source_record_rejects_empty_narrative():
    with pytest.raises(ValidationError):
        SourceRecord(id="1", text=["  "], labels=["Section 34 in The Indian Penal Code"])


def test_reviewed_annotation_requires_real_reviewer_identifier():
    payload = dict(
        record_id="fixture-1",
        narrative="Explicitly synthetic unit-test fixture.",
        language="en",
        event_date=date(2024, 1, 1),
        source_type="synthetic",
        original_ipc_labels=[],
        candidate_bns_labels=[],
        statutory_conditions=[],
        missing_information=[],
        clarification_questions=[],
        contradictions=[],
        source_references=["unit-test"],
        annotation_status="reviewed",
        reviewer_identifier=None,
        dataset_version="test",
    )
    with pytest.raises(ValidationError):
        BenchmarkAnnotation(**payload)


def test_unannotated_candidate_is_valid_without_reviewer():
    item = BenchmarkAnnotation(
        record_id="fixture-2",
        narrative="Explicitly synthetic unit-test fixture.",
        language="en",
        source_type="synthetic",
        original_ipc_labels=[],
        candidate_bns_labels=[],
        statutory_conditions=[],
        missing_information=[],
        clarification_questions=[],
        contradictions=[],
        source_references=["unit-test"],
        annotation_status="unannotated",
        dataset_version="test",
    )
    assert item.reviewer_identifier is None

