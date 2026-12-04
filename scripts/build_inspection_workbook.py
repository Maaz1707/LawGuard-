#!/usr/bin/env python3
"""Build a local, privacy-conscious Excel workbook for academic inspection."""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "datasets/processed"
OUTPUT = PROCESSED / "lawguard_dataset_inspection.xlsx"
ILLEGAL_XML = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]")
csv.field_size_limit(sys.maxsize)


def safe_cell(value: Any, limit: int = 30_000) -> Any:
    if value is None:
        return ""
    if not isinstance(value, str):
        return value
    value = ILLEGAL_XML.sub("", value)[:limit]
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


def add_rows_sheet(workbook: Workbook, title: str, headers: list[str], rows) -> None:
    sheet = workbook.create_sheet(title)
    sheet.append(headers)
    row_count = 1
    for row in rows:
        sheet.append([safe_cell(row.get(header, "")) for header in headers])
        row_count += 1
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{row_count}"


def flatten(prefix: str, value: Any):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from flatten(f"{prefix}.{key}" if prefix else str(key), child)
    elif isinstance(value, list):
        yield prefix, json.dumps(value, ensure_ascii=False)
    else:
        yield prefix, value


def main() -> None:
    stats = json.loads((PROCESSED / "dataset_statistics.json").read_text(encoding="utf-8"))
    quality = json.loads((PROCESSED / "data_quality_report.json").read_text(encoding="utf-8"))
    workbook = Workbook(write_only=True)
    overview = workbook.create_sheet("Dataset overview")
    overview.append(["Field", "Value"])
    for key, value in flatten("", stats):
        overview.append([safe_cell(key), safe_cell(value)])
    overview.append(["workbook_note", "Filtered record narratives use redacted cleaned text and are truncated to 30,000 characters per Excel cell. Row-level workbook is local-only pending privacy review."])

    with (PROCESSED / "cleaned_dataset.csv").open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = list(reader.fieldnames or [])
        add_rows_sheet(workbook, "Filtered records", headers, reader)
    with (PROCESSED / "label_distribution.csv").open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        add_rows_sheet(workbook, "Label distribution", list(reader.fieldnames or []), reader)
    with (PROCESSED / "mapping_review_queue.csv").open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        add_rows_sheet(workbook, "Mapping status", list(reader.fieldnames or []), reader)

    findings = workbook.create_sheet("Data quality findings")
    findings.append(["Finding", "Value"])
    for key, value in flatten("", quality):
        findings.append([safe_cell(key), safe_cell(value)])
    with (PROCESSED / "dataset_sources.csv").open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        add_rows_sheet(workbook, "Dataset provenance", list(reader.fieldnames or []), reader)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUTPUT)
    print(f"wrote {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

