#!/usr/bin/env python3
"""Split the existing calibration partition without touching validation or test."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SEED = 42


def stable_key(group: str) -> str:
    return hashlib.sha256(f"lawguard-calibration-v1:{SEED}:{group}".encode()).hexdigest()


def main() -> None:
    split_path = ROOT / "datasets/processed/split_manifest.csv"
    manifest = pd.read_csv(split_path, dtype=str).fillna("")
    original_hash = hashlib.sha256(split_path.read_bytes()).hexdigest()
    calibration = manifest[manifest.split == "calibration"].copy()
    groups = (
        calibration.groupby("leakage_group", as_index=False)
        .agg(record_count=("record_id", "size"))
    )
    groups["stable_key"] = groups.leakage_group.map(stable_key)
    groups = groups.sort_values("stable_key")
    counts = {"probability_calibration": 0, "conformal_fit": 0}
    assignment: dict[str, str] = {}
    for row in groups.itertuples(index=False):
        role = min(counts, key=lambda name: (counts[name], name))
        assignment[row.leakage_group] = role
        counts[role] += int(row.record_count)
    calibration["calibration_role"] = calibration.leakage_group.map(assignment)
    calibration["protocol_version"] = "1.0.0"
    calibration["seed"] = SEED
    output = ROOT / "datasets/processed/calibration_fit_manifest.csv"
    calibration[["record_id", "leakage_group", "calibration_role", "protocol_version", "seed"]].to_csv(output, index=False)
    crossings = calibration.groupby("leakage_group").calibration_role.nunique()
    after_hash = hashlib.sha256(split_path.read_bytes()).hexdigest()
    summary = {
        "protocol_version": "1.0.0",
        "seed": SEED,
        "method": "deterministic hash-randomized, leakage-group-disjoint, approximately equal split",
        "roles": {key: int(value) for key, value in calibration.calibration_role.value_counts().items()},
        "source_calibration_records": len(calibration),
        "group_crossing_violations": int((crossings > 1).sum()),
        "test_records_used": 0,
        "original_split_manifest_sha256_before": original_hash,
        "original_split_manifest_sha256_after": after_hash,
        "original_manifest_unchanged": original_hash == after_hash,
        "calibration_manifest_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }
    (ROOT / "datasets/processed/calibration_protocol_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    if summary["group_crossing_violations"] or not summary["original_manifest_unchanged"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

