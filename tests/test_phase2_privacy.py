import json
from pathlib import Path

from ml.privacy.redaction import PrivacyRedactor


def test_privacy_redactor_is_idempotent_and_preserves_statutes():
    redactor = PrivacyRedactor()
    text = "Mr. Fictional Kumar cited Section 302 IPC and emailed fake@example.org."
    once, findings = redactor.redact(text)
    twice, second_findings = redactor.redact(once)
    assert once == twice
    assert not second_findings
    assert "Section 302 IPC" in once
    assert {item.entity_type for item in findings} == {"PERSON_TITLE", "EMAIL"}


def test_privacy_evaluation_uses_only_explicit_synthetic_ground_truth():
    fixture = json.loads(Path("datasets/benchmark/privacy_redaction_eval.json").read_text())
    report = json.loads(Path("reports/privacy_redaction_evaluation.json").read_text())
    assert "explicitly synthetic" in fixture["dataset_type"]
    assert report["synthetic_cases"] == len(fixture["cases"])
    assert report["entity_level"]["false_negative"] == 0
    assert report["publication_gate"]["status"] == "blocked"
    assert report["local_aggregate_audit"]["narrative_or_identifier_samples_written"] == 0

