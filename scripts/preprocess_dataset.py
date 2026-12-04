#!/usr/bin/env python3
"""Validate, inspect, filter, redact, and export the genuine LeSICiN records."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import time
import unicodedata
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import HashingVectorizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.common.schemas import SourceRecord


IPC_RE = re.compile(r"^Section\s+(\d+[A-Z]?)\s+in\s+The Indian Penal Code$", re.I)
WHITESPACE_RE = re.compile(r"[\t\r\f\v ]+")
PII_PATTERNS = {
    "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    "indian_mobile": re.compile(r"(?<!\d)(?:\+?91[-\s]?)?[6-9]\d{9}(?!\d)"),
    "aadhaar_like": re.compile(r"(?<!\d)\d{4}[ -]\d{4}[ -]\d{4}(?!\d)"),
    "pan_like": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
}
SCRIPT_RANGES = {
    "hi-likely": ("\u0900", "\u097f"),
    "bn-likely": ("\u0980", "\u09ff"),
    "pa-likely": ("\u0a00", "\u0a7f"),
    "gu-likely": ("\u0a80", "\u0aff"),
    "or-likely": ("\u0b00", "\u0b7f"),
    "ta-likely": ("\u0b80", "\u0bff"),
    "te-likely": ("\u0c00", "\u0c7f"),
    "ml-likely": ("\u0d00", "\u0d7f"),
}


def normalize_text(parts: Iterable[str]) -> str:
    paragraphs = []
    for part in parts:
        value = unicodedata.normalize("NFKC", str(part)).replace("\x00", "")
        value = WHITESPACE_RE.sub(" ", value).strip()
        if value:
            paragraphs.append(value)
    return "\n\n".join(paragraphs)


def redact(text: str) -> tuple[str, list[str]]:
    flags: list[str] = []
    for name, pattern in PII_PATTERNS.items():
        if pattern.search(text):
            flags.append(name)
            text = pattern.sub(f"[REDACTED_{name.upper()}]", text)
    return text, flags


def language_heuristic(text: str) -> str:
    counts = {name: sum(start <= char <= end for char in text) for name, (start, end) in SCRIPT_RANGES.items()}
    name, count = max(counts.items(), key=lambda item: item[1])
    latin = sum(("A" <= char <= "Z") or ("a" <= char <= "z") for char in text)
    if count > max(20, latin * 0.05):
        return name
    return "en-likely" if latin else "und"


def ipc_section(label: str) -> str | None:
    match = IPC_RE.match(label.strip())
    return match.group(1).upper() if match else None


class UnionFind:
    def __init__(self, size: int):
        self.parent = list(range(size))

    def find(self, value: int) -> int:
        while self.parent[value] != value:
            self.parent[value] = self.parent[self.parent[value]]
            value = self.parent[value]
        return value

    def union(self, left: int, right: int) -> None:
        a, b = self.find(left), self.find(right)
        if a != b:
            self.parent[max(a, b)] = min(a, b)


def near_duplicate_groups(texts: list[str], exact_hashes: list[str]) -> tuple[list[str | None], dict[str, Any]]:
    excerpts = [text[:3000] + " " + text[-3000:] if len(text) > 6000 else text for text in texts]
    vectorizer = HashingVectorizer(n_features=64, alternate_sign=True, norm=None, ngram_range=(1, 2))
    matrix = vectorizer.transform(excerpts).toarray()
    signatures = np.packbits(matrix >= 0, axis=1, bitorder="little").view(np.uint64).reshape(-1)
    uf = UnionFind(len(texts))
    buckets: dict[tuple[int, int], list[int]] = defaultdict(list)
    compared: set[tuple[int, int]] = set()
    skipped_large_buckets = 0
    for index, signature in enumerate(signatures):
        sig_int = int(signature)
        for band in range(4):
            key = (band, (sig_int >> (band * 16)) & 0xFFFF)
            candidates = buckets[key]
            if len(candidates) > 500:
                skipped_large_buckets += 1
                candidates = candidates[-50:]
            for other in candidates:
                pair = (other, index)
                if pair in compared or exact_hashes[other] == exact_hashes[index]:
                    continue
                compared.add(pair)
                if (int(signatures[other]) ^ sig_int).bit_count() <= 3:
                    uf.union(other, index)
            buckets[key].append(index)
    components: dict[int, list[int]] = defaultdict(list)
    for i in range(len(texts)):
        components[uf.find(i)].append(i)
    result: list[str | None] = [None] * len(texts)
    duplicate_components = 0
    for members in components.values():
        if len(members) < 2:
            continue
        duplicate_components += 1
        group_id = "near-" + hashlib.sha256("|".join(map(str, members)).encode()).hexdigest()[:16]
        for member in members:
            result[member] = group_id
    return result, {
        "method": "64-bit signed hashing-vectorizer SimHash approximation on bounded excerpts; Hamming distance <= 3",
        "candidate_pairs_compared": len(compared),
        "near_duplicate_groups": duplicate_components,
        "records_in_near_duplicate_groups": sum(v is not None for v in result),
        "large_bucket_truncations": skipped_large_buckets,
    }


def quantiles(values: list[int]) -> dict[str, float]:
    array = np.asarray(values)
    return {name: float(np.quantile(array, q)) for name, q in [("min", 0), ("p25", .25), ("median", .5), ("p75", .75), ("p95", .95), ("p99", .99), ("max", 1)]}


def json_list(values: Iterable[str]) -> str:
    return json.dumps(list(values), ensure_ascii=False)


def neutralize_excel(value: Any) -> Any:
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def run(config_path: Path) -> None:
    started = time.perf_counter()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    source_dir = Path(config["source_dir"])
    processed = Path(config["processed_dir"])
    reports = Path(config["reports_dir"])
    figures = reports / "figures"
    processed.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    vocab = json.loads((source_dir / "label_vocab.json").read_text(encoding="utf-8"))
    allowed_labels = set(vocab)
    mapping = pd.read_csv(config["mapping_path"], dtype=str).fillna("")
    mapping_by_ipc: dict[str, list[str]] = (
        mapping.groupby("ipc_section")["bns_section"].apply(lambda s: sorted(set(s))).to_dict()
    )

    train_counts: Counter[str] = Counter()
    for line in (source_dir / "train.jsonl").open(encoding="utf-8"):
        item = json.loads(line)
        train_counts.update(item.get("labels", []))
    eligible = [
        label for label, count in train_counts.most_common()
        if count >= config["min_label_train_count"] and ipc_section(label) in mapping_by_ipc
    ]
    selected_labels = eligible[: config["max_selected_labels"]]
    selected_set = set(selected_labels)

    rows: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    missing_counts = Counter()
    duplicate_ids = Counter()
    for partition in ("train", "dev", "test"):
        with (source_dir / f"{partition}.jsonl").open(encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                try:
                    raw = json.loads(line)
                    record = SourceRecord.model_validate(raw)
                except Exception as exc:
                    invalid.append({"partition": partition, "line": line_number, "reason": str(exc)[:500]})
                    continue
                duplicate_ids[record.id] += 1
                unknown = sorted(set(record.labels) - allowed_labels)
                if unknown:
                    invalid.append({"partition": partition, "line": line_number, "reason": f"unknown labels: {unknown}"})
                    continue
                narrative = normalize_text(record.text)
                cleaned, privacy_flags = redact(narrative)
                exact_hash = hashlib.sha256(cleaned.lower().encode("utf-8")).hexdigest()
                sections = [section for label in record.labels if (section := ipc_section(label))]
                bns = sorted({candidate for section in sections for candidate in mapping_by_ipc.get(section, [])}, key=lambda x: (int(re.match(r"\d+", x).group()), x))
                mapped_count = sum(section in mapping_by_ipc for section in sections)
                status = "fully_mapped" if mapped_count == len(sections) else ("partially_mapped" if mapped_count else "unmapped")
                row = {
                    "record_id": record.id,
                    "source_dataset": "LeSICiN-Zenodo-6053791",
                    "source_partition": partition,
                    "original_narrative": narrative,
                    "narrative": cleaned,
                    "language": language_heuristic(cleaned),
                    "original_ipc_labels": record.labels,
                    "selected_ipc_labels": [label for label in record.labels if label in selected_set],
                    "candidate_bns_labels": bns,
                    "mapping_status": status,
                    "exact_duplicate_group": "exact-" + exact_hash[:16],
                    "privacy_flags": privacy_flags,
                    "char_length": len(cleaned),
                    "token_length": len(cleaned.split()),
                    "label_count": len(record.labels),
                    "synthetic": False,
                }
                rows.append(row)

    texts = [row["narrative"] for row in rows]
    exact_hashes = [row["exact_duplicate_group"] for row in rows]
    near_groups, near_stats = near_duplicate_groups(texts, exact_hashes)
    for row, group in zip(rows, near_groups):
        row["near_duplicate_group"] = group

    all_frame = pd.DataFrame(rows)
    filtered = all_frame[all_frame["selected_ipc_labels"].map(bool)].copy()
    for column in ["original_ipc_labels", "selected_ipc_labels", "candidate_bns_labels", "privacy_flags"]:
        filtered[column] = filtered[column].map(json_list)

    filtered_columns = [
        "record_id", "source_dataset", "source_partition", "original_narrative", "original_ipc_labels",
        "selected_ipc_labels", "candidate_bns_labels", "mapping_status", "synthetic"
    ]
    filtered[filtered_columns].to_csv(processed / "filtered_dataset.csv", index=False)
    cleaned_columns = [
        "record_id", "source_dataset", "source_partition", "narrative", "language", "original_ipc_labels",
        "selected_ipc_labels", "candidate_bns_labels", "mapping_status", "privacy_flags", "synthetic"
    ]
    filtered[cleaned_columns].to_csv(processed / "cleaned_dataset.csv", index=False)
    lawguard_columns = cleaned_columns + [
        "exact_duplicate_group", "near_duplicate_group", "char_length", "token_length", "label_count"
    ]
    filtered[lawguard_columns].to_csv(processed / "lawguard_dataset.csv", index=False)
    with (processed / "lawguard_dataset.jsonl").open("w", encoding="utf-8") as handle:
        for row in filtered[lawguard_columns].to_dict("records"):
            row["near_duplicate_group"] = None if pd.isna(row["near_duplicate_group"]) else row["near_duplicate_group"]
            for column in ["original_ipc_labels", "selected_ipc_labels", "candidate_bns_labels", "privacy_flags"]:
                row[column] = json.loads(row[column])
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    label_rows = []
    for label in vocab:
        section = ipc_section(label)
        counts = {part: 0 for part in ["train", "dev", "test"]}
        for part in counts:
            counts[part] = int(sum(label in labels for labels in all_frame.loc[all_frame.source_partition == part, "original_ipc_labels"]))
        label_rows.append({
            "label": label,
            "ipc_section": section,
            **{f"{part}_count": value for part, value in counts.items()},
            "total_count": sum(counts.values()),
            "selected": label in selected_set,
            "candidate_bns_sections": json_list(mapping_by_ipc.get(section or "", [])),
            "mapping_status": "candidate_unreviewed" if section in mapping_by_ipc else "unmapped",
        })
    label_distribution = pd.DataFrame(label_rows).sort_values("train_count", ascending=False)
    label_distribution.to_csv(processed / "label_distribution.csv", index=False)

    review_queue = label_distribution[["label", "ipc_section", "candidate_bns_sections", "mapping_status", "train_count", "total_count"]].copy()
    review_queue["legal_review_status"] = "unreviewed"
    review_queue["reviewer_identifier"] = ""
    review_queue["review_notes"] = ""
    review_queue.to_csv(processed / "mapping_review_queue.csv", index=False)

    exact_sizes = all_frame.groupby("exact_duplicate_group").size()
    cross_partition_exact = int(sum(
        all_frame.loc[all_frame.exact_duplicate_group == group, "source_partition"].nunique() > 1
        for group in exact_sizes[exact_sizes > 1].index
    ))
    near_values = all_frame.dropna(subset=["near_duplicate_group"])
    cross_partition_near = int(sum(
        near_values.loc[near_values.near_duplicate_group == group, "source_partition"].nunique() > 1
        for group in near_values.near_duplicate_group.unique()
    ))
    language_counts = all_frame["language"].value_counts().to_dict()
    privacy_counts = Counter(flag for values in all_frame["privacy_flags"] for flag in values)
    partition_counts = all_frame["source_partition"].value_counts().to_dict()
    label_cardinality = all_frame["label_count"].value_counts().sort_index().to_dict()
    stats = {
        "dataset_version": "LeSICiN-Zenodo-6053791",
        "generated_at_utc": pd.Timestamp.now(tz="UTC").isoformat(),
        "total_valid_records": len(all_frame),
        "total_invalid_records": len(invalid),
        "official_partition_counts": {k: int(v) for k, v in partition_counts.items()},
        "available_fields": ["id", "text", "labels"],
        "statute_record_count": sum(1 for line in (source_dir / "secs.jsonl").open(encoding="utf-8") if line.strip()),
        "source_label_count": len(vocab),
        "selected_label_count": len(selected_labels),
        "filtered_record_count": len(filtered),
        "missing_values": {"id": 0, "text": 0, "labels": 0},
        "duplicate_source_ids": int(sum(v > 1 for v in duplicate_ids.values())),
        "exact_duplicate_groups": int(sum(exact_sizes > 1)),
        "exact_duplicate_records": int(exact_sizes[exact_sizes > 1].sum()),
        "cross_partition_exact_duplicate_groups": cross_partition_exact,
        "near_duplicates": near_stats,
        "cross_partition_near_duplicate_groups": cross_partition_near,
        "narrative_char_length": quantiles(all_frame["char_length"].tolist()),
        "narrative_token_length": quantiles(all_frame["token_length"].tolist()),
        "multi_label": {
            "records_with_multiple_labels": int(sum(all_frame.label_count > 1)),
            "mean_labels_per_record": float(all_frame.label_count.mean()),
            "max_labels_per_record": int(all_frame.label_count.max()),
            "distribution": {str(k): int(v) for k, v in label_cardinality.items()},
        },
        "language_distribution_heuristic": {str(k): int(v) for k, v in language_counts.items()},
        "potential_personal_information_pattern_counts": dict(privacy_counts),
        "mapping_status_filtered": {str(k): int(v) for k, v in filtered.mapping_status.value_counts().items()},
        "selection": {
            "method": "top training-frequency IPC labels with an official NCRB correspondence and minimum configured support",
            "minimum_training_count": config["min_label_train_count"],
            "maximum_labels": config["max_selected_labels"],
            "selected_labels": selected_labels,
        },
        "leakage_limitations": [
            "No stable related-case identifier is provided by the source schema; exact and near-text grouping is used.",
            "No translation or synthetic-variant identifiers are present in the source release.",
            "Near-duplicate detection is approximate and bounded; large candidate buckets are truncated and reported."
        ],
        "elapsed_seconds": time.perf_counter() - started,
    }
    (processed / "dataset_statistics.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    quality = {
        "schema_invalid_records": invalid,
        "unknown_label_records": sum("unknown labels" in item["reason"] for item in invalid),
        "privacy_redaction_is_complete": False,
        "privacy_review_required": True,
        "formula_injection_controls_required_for_workbook": True,
        "exact_and_near_duplicate_summary": {
            "exact_duplicate_groups": stats["exact_duplicate_groups"],
            "cross_partition_exact_groups": cross_partition_exact,
            "cross_partition_near_groups": cross_partition_near,
        },
        "legal_validation": "No candidate BNS mapping has qualified legal approval.",
    }
    (processed / "data_quality_report.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")

    plt.figure(figsize=(8, 5))
    plt.hist(np.clip(all_frame.token_length, 0, all_frame.token_length.quantile(.99)), bins=50, color="#174a7e")
    plt.xlabel("Narrative tokens (clipped at p99)")
    plt.ylabel("Records")
    plt.tight_layout()
    plt.savefig(figures / "narrative_length_distribution.png", dpi=180)
    plt.close()
    top = label_distribution.head(25).sort_values("total_count")
    plt.figure(figsize=(9, 8))
    plt.barh(top.ipc_section, top.total_count, color="#d1495b")
    plt.xlabel("Records")
    plt.ylabel("IPC section")
    plt.tight_layout()
    plt.savefig(figures / "label_distribution_top25.png", dpi=180)
    plt.close()

    card = f"""# LawGuard processed dataset card

## Source and licence

The processed records derive from the LeSICiN release at Zenodo DOI 10.5281/zenodo.6053791 (CC BY 4.0). Generated locally on {stats['generated_at_utc']}. Row-level files are excluded from public Git pending privacy and redistribution review.

## Counts

There are {len(all_frame):,} valid source records across train/dev/test ({partition_counts.get('train',0):,}/{partition_counts.get('dev',0):,}/{partition_counts.get('test',0):,}). The coverage-driven filter selected {len(selected_labels)} IPC labels and retained {len(filtered):,} records. All original labels, including secondary labels, are preserved.

## Intended use

Research on multi-label IPC statute identification, candidate IPC-to-BNS correspondence, calibration, and human-supervised legal decision support. It is not legal advice and is not evidence of criminal liability.

## Candidate BNS status

BNS labels are mechanically linked through the official NCRB correspondence table and are unreviewed candidates, not legally validated ground truth. Differences in elements, exceptions, punishment, scope, and commencement require qualified legal review.

## Privacy and limitations

Automated pattern redaction covers limited identifiers and cannot guarantee anonymisation. Court-language domain shift, incomplete labels, approximate duplicate detection, no related-case key, and temporal/legal change limit conclusions. The language field is a Unicode-script heuristic, not a trained language detector.
"""
    (processed / "dataset_card.md").write_text(card, encoding="utf-8")
    report = f"""# Preprocessing report

Unicode NFKC normalization, control-character removal, whitespace normalization, Pydantic schema validation, source-vocabulary label validation, conservative identifier-pattern redaction, exact hashing, and approximate near-duplicate grouping were applied. {len(invalid)} invalid records were excluded with reason codes.

The selection ranked training labels by actual frequency, required at least {config['min_label_train_count']} training instances and an official NCRB candidate correspondence, then retained at most {config['max_selected_labels']}. It selected {len(selected_labels)} labels and {len(filtered):,} records. Original multi-label annotations were never reduced in exports; `selected_ipc_labels` is an additional field.

The source partitions were retained. Leakage checks found {cross_partition_exact} exact-duplicate groups and {cross_partition_near} approximate near-duplicate groups spanning official partitions. Derived training manifests must group or exclude these before fitting. No source field supports reliable related-case, translation-family, or synthetic-variant grouping.

Automated privacy filtering is incomplete and all row-level exports require human privacy review before release. Candidate BNS mappings remain `unreviewed` and are not classification ground truth.
"""
    (processed / "preprocessing_report.md").write_text(report, encoding="utf-8")
    print(json.dumps({"valid": len(all_frame), "filtered": len(filtered), "selected_labels": len(selected_labels), "invalid": len(invalid), "elapsed_seconds": stats["elapsed_seconds"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/pipeline.json"))
    run(parser.parse_args().config)

