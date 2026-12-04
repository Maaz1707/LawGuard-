#!/usr/bin/env python3
"""Evaluate redaction on synthetic ground truth and audit local records in aggregate."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.privacy.redaction import PrivacyRedactor


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    fixture_path = ROOT / "datasets/benchmark/privacy_redaction_eval.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    redactor = PrivacyRedactor()
    true_positive = false_positive = false_negative = 0
    preservation_checks = 0
    preservation_passes = 0
    case_results = []
    for case in fixture["cases"]:
        redacted, findings = redactor.redact(case["text"])
        expected = Counter((item["type"], item["text"]) for item in case["entities"])
        observed = Counter((item.entity_type, item.text) for item in findings)
        overlap = expected & observed
        tp = sum(overlap.values())
        fp = sum((observed - expected).values())
        fn = sum((expected - observed).values())
        true_positive += tp
        false_positive += fp
        false_negative += fn
        preserved = [value in redacted for value in case.get("preserve", [])]
        preservation_checks += len(preserved)
        preservation_passes += sum(preserved)
        case_results.append({"id": case["id"], "tp": tp, "fp": fp, "fn": fn, "preservation_passed": all(preserved)})
    precision = true_positive / max(true_positive + false_positive, 1)
    recall = true_positive / max(true_positive + false_negative, 1)

    aggregate_counts: Counter[str] = Counter()
    records_with_new_findings = 0
    scanned = 0
    # Scan already-cleaned local narratives; never write text or findings to the report.
    for chunk in pd.read_csv(
        ROOT / "datasets/processed/cleaned_dataset.csv",
        usecols=["narrative"], dtype=str, chunksize=1000,
    ):
        for narrative in chunk.narrative.fillna(""):
            scanned += 1
            findings = redactor.detect(narrative)
            if findings:
                records_with_new_findings += 1
                aggregate_counts.update(item.entity_type for item in findings)
    report = {
        "evaluation_version": "1.0.0",
        "fixture_type": fixture["dataset_type"],
        "synthetic_cases": len(fixture["cases"]),
        "entity_level": {
            "true_positive": true_positive,
            "false_positive": false_positive,
            "false_negative": false_negative,
            "precision": precision,
            "recall": recall,
            "f1": 2 * precision * recall / max(precision + recall, 1e-12),
        },
        "safe_text_preservation": {
            "checks": preservation_checks,
            "passes": preservation_passes,
            "rate": preservation_passes / max(preservation_checks, 1),
        },
        "case_results": case_results,
        "local_aggregate_audit": {
            "records_scanned": scanned,
            "records_with_additional_findings": records_with_new_findings,
            "finding_counts": dict(aggregate_counts),
            "narrative_or_identifier_samples_written": 0,
        },
        "publication_gate": {
            "status": "blocked",
            "reason": "Rule-based redaction cannot establish complete anonymisation; qualified human privacy review and release approval remain required."
        },
    }
    output = ROOT / "reports/privacy_redaction_evaluation.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if false_negative or false_positive or preservation_passes != preservation_checks:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

