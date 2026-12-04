import json
from pathlib import Path

import pytest

from services.api.review_store import ReviewAuthorizationError, ReviewerRegistry, ReviewStore


def write_registry(path: Path, reviewers):
    path.write_text(json.dumps({"registry_version": "test", "reviewers": reviewers}), encoding="utf-8")


def test_empty_registry_cannot_create_legal_validation(tmp_path):
    registry_path = tmp_path / "reviewers.json"
    write_registry(registry_path, [])
    store = ReviewStore(tmp_path / "reviews.sqlite", ReviewerRegistry(registry_path))
    with pytest.raises(ReviewAuthorizationError):
        store.submit_mapping_review("302", "103", "legally_validated", "unknown", "https://official.example/source", "")
    assert store.list_mapping_reviews() == []


def test_authorized_review_is_append_only_and_traceable(tmp_path):
    registry_path = tmp_path / "reviewers.json"
    write_registry(registry_path, [{
        "reviewer_id": "synthetic-test-reviewer",
        "active": True,
        "can_validate_mapping": True,
        "can_validate_annotation": True,
        "qualification_reference": "explicitly synthetic unit-test qualification"
    }])
    store = ReviewStore(tmp_path / "reviews.sqlite", ReviewerRegistry(registry_path))
    first = store.submit_mapping_review("302", "103", "in_review", "synthetic-test-reviewer", "https://official.example/one", "first")
    second = store.submit_mapping_review("302", "103", "legally_validated", "synthetic-test-reviewer", "https://official.example/two", "second")
    assert second["review_id"] > first["review_id"]
    latest = store.latest_mapping_review("302", "103")
    assert latest["status"] == "legally_validated"
    assert len(store.list_mapping_reviews()) == 2


def test_statutory_condition_registry_has_no_fake_validations():
    conditions = json.loads(Path("knowledge/statutes/conditions-v1.json").read_text())
    assert conditions["provisions"] == []
    assert conditions["legal_validation_count"] == 0

