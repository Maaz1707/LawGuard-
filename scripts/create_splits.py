#!/usr/bin/env python3
"""Create leakage-controlled train/validation/calibration/test manifests."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd


def parse_labels(value: str) -> list[str]:
    return json.loads(value)


def group_id(row: pd.Series) -> str:
    near = row.get("near_duplicate_group")
    if isinstance(near, str) and near:
        return near
    return str(row["exact_duplicate_group"])


def greedy_multilabel_dev_split(frame: pd.DataFrame, seed: int) -> dict[str, str]:
    rng = np.random.default_rng(seed)
    grouped: dict[str, list[int]] = defaultdict(list)
    for index, group in frame["leakage_group"].items():
        grouped[group].append(index)
    label_totals: Counter[str] = Counter()
    group_info = []
    for group, indices in grouped.items():
        counts: Counter[str] = Counter()
        for labels in frame.loc[indices, "selected_labels_parsed"]:
            counts.update(labels)
        label_totals.update(counts)
        rarity = sum(value / max(label_totals.get(label, value), 1) for label, value in counts.items())
        group_info.append((group, indices, counts, rarity, float(rng.random())))
    # Recompute rarity from global totals and place rare/large groups first.
    group_info = [
        (g, idx, counts, sum(count / label_totals[label] for label, count in counts.items()), tie)
        for g, idx, counts, _, tie in group_info
    ]
    group_info.sort(key=lambda item: (-item[3], -len(item[1]), item[4]))
    assignments: dict[str, str] = {}
    current = {"validation": Counter(), "calibration": Counter()}
    sizes = {"validation": 0, "calibration": 0}
    target = len(frame) / 2
    for group, indices, counts, _, _ in group_info:
        objectives = {}
        for split in ["validation", "calibration"]:
            other = "calibration" if split == "validation" else "validation"
            proposed_size = sizes[split] + len(indices)
            size_penalty = ((proposed_size - sizes[other]) / max(target, 1)) ** 2
            label_penalty = 0.0
            for label, total in label_totals.items():
                proposed = current[split][label] + counts.get(label, 0)
                label_penalty += ((proposed - current[other][label]) / max(total, 1)) ** 2
            objectives[split] = size_penalty + label_penalty
        split = min(objectives, key=lambda name: (objectives[name], sizes[name], name))
        assignments[group] = split
        sizes[split] += len(indices)
        current[split].update(counts)
    return assignments


def run(config_path: Path) -> None:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    data_path = Path(config["processed_dir"]) / "lawguard_dataset.csv"
    usecols = ["record_id", "source_partition", "selected_ipc_labels", "exact_duplicate_group", "near_duplicate_group"]
    frame = pd.read_csv(data_path, usecols=usecols, dtype=str).fillna("")
    frame["selected_labels_parsed"] = frame["selected_ipc_labels"].map(parse_labels)
    frame["leakage_group"] = frame.apply(group_id, axis=1)
    frame["split"] = ""
    frame["exclusion_reason"] = ""

    test_groups = set(frame.loc[frame.source_partition == "test", "leakage_group"])
    test_mask = frame.source_partition == "test"
    frame.loc[test_mask, "split"] = "test"
    conflicts_test = (~test_mask) & frame.leakage_group.isin(test_groups)
    frame.loc[conflicts_test, "exclusion_reason"] = "duplicate_or_near_duplicate_group_present_in_official_test"

    eligible_train = (frame.source_partition == "train") & ~conflicts_test
    train_groups = set(frame.loc[eligible_train, "leakage_group"])
    frame.loc[eligible_train, "split"] = "train"

    eligible_dev = (frame.source_partition == "dev") & ~conflicts_test
    conflicts_train = eligible_dev & frame.leakage_group.isin(train_groups)
    frame.loc[conflicts_train, "exclusion_reason"] = "duplicate_or_near_duplicate_group_present_in_train"
    eligible_dev &= ~conflicts_train
    dev = frame.loc[eligible_dev].copy()
    assignments = greedy_multilabel_dev_split(dev, int(config["seed"]))
    frame.loc[eligible_dev, "split"] = frame.loc[eligible_dev, "leakage_group"].map(assignments)

    # Verify that no included group crosses a derived split.
    included = frame[frame.split != ""]
    crossing = included.groupby("leakage_group")["split"].nunique()
    if int((crossing > 1).sum()):
        raise RuntimeError("leakage groups cross derived splits")
    if set(frame.loc[frame.split == "test", "source_partition"]) != {"test"}:
        raise RuntimeError("non-official records entered final test")

    output = Path(config["processed_dir"]) / "split_manifest.csv"
    manifest = frame[["record_id", "source_partition", "split", "leakage_group", "exclusion_reason"]].copy()
    manifest["dataset_version"] = "LawGuard-LeSICiN-processed-v1.0.0"
    manifest["seed"] = int(config["seed"])
    manifest.to_csv(output, index=False)
    summary = {
        "dataset_version": "LawGuard-LeSICiN-processed-v1.0.0",
        "seed": int(config["seed"]),
        "strategy": "official train retained; official dev group-aware greedy multi-label split; official test isolated; earlier-partition duplicate conflicts excluded",
        "counts": {str(k): int(v) for k, v in frame.split.replace("", "excluded").value_counts().items()},
        "exclusion_reasons": {str(k): int(v) for k, v in frame.loc[frame.exclusion_reason != "", "exclusion_reason"].value_counts().items()},
        "group_crossing_violations": int((crossing > 1).sum()),
        "manifest_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }
    (Path(config["processed_dir"]) / "split_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/pipeline.json"))
    run(parser.parse_args().config)

