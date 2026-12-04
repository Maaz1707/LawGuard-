#!/usr/bin/env python3
"""Create genuine, unreviewed LawGuard-Bench source candidate queues."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.common.schemas import BenchmarkAnnotation


TARGETS = {
    "standard": 1000,
    "multi_label": 500,
    "ambiguous": 300,
    "incomplete": 300,
    "counterfactual": 400,
    "multilingual": 500,
}


def stable_order(value: str) -> str:
    return hashlib.sha256(("lawguard-bench-v0.1:" + value).encode()).hexdigest()


def main() -> None:
    path = Path("datasets/processed/lawguard_dataset.csv")
    frame = pd.read_csv(
        path,
        usecols=["record_id", "narrative", "language", "original_ipc_labels", "candidate_bns_labels", "label_count"],
        dtype=str,
    ).fillna("")
    frame["label_count"] = frame["label_count"].astype(int)
    frame["order"] = frame.record_id.map(stable_order)
    single = frame[frame.label_count == 1].sort_values("order").head(TARGETS["standard"])
    multi = frame[frame.label_count > 1].sort_values("order").head(TARGETS["multi_label"])
    multilingual_candidates = frame[~frame.language.isin(["en-likely", "und"])].sort_values("order").head(TARGETS["multilingual"])
    selected = pd.concat([single, multi, multilingual_candidates]).drop_duplicates("record_id")
    out = Path("datasets/benchmark/lawguard_bench_candidates.jsonl")
    with out.open("w", encoding="utf-8") as handle:
        for row in selected.itertuples(index=False):
            annotation = BenchmarkAnnotation(
                record_id=f"lesicin:{row.record_id}",
                narrative=row.narrative,
                language=row.language,
                source_type="source",
                original_ipc_labels=json.loads(row.original_ipc_labels),
                candidate_bns_labels=json.loads(row.candidate_bns_labels),
                statutory_conditions=[],
                missing_information=[],
                clarification_questions=[],
                contradictions=[],
                source_references=["https://doi.org/10.5281/zenodo.6053791", f"source_record:{row.record_id}"],
                annotation_status="unannotated",
                reviewer_identifier=None,
                dataset_version="LawGuard-Bench-candidates-v0.1.0",
            )
            handle.write(annotation.model_dump_json() + "\n")
    report = {
        "version": "0.1.0-candidates",
        "target_total": 3000,
        "targets": TARGETS,
        "genuine_unreviewed_source_candidates": len(selected),
        "candidate_selection": {
            "single_label_standard_candidates": len(single),
            "multi_label_candidates": len(multi),
            "non_latin_script_candidates_needing_language_review": len(multilingual_candidates),
        },
        "validated_ground_truth_examples": 0,
        "synthetic_examples": 0,
        "counterfactual_examples": 0,
        "reviewer_approvals": 0,
        "unfilled_targets": ["ambiguous", "incomplete", "counterfactual", "multilingual shortfall"],
        "warning": "Candidate selection is not annotation. Empty condition/missing-information fields require qualified review."
    }
    Path("datasets/benchmark/benchmark_build_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

