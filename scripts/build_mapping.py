#!/usr/bin/env python3
"""Extract candidate IPC-to-BNS correspondence from the official NCRB table."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd


SOURCE_URL = "https://www.ncrb.mha.gov.in/uploads/SankalanPortal/SectionTableBNS.html"
EFFECTIVE_DATE = "2024-07-01"
SECTION_RE = re.compile(r"^\s*(\d+[A-Z]?)", re.IGNORECASE)


def section_number(value: object) -> str | None:
    if pd.isna(value):
        return None
    match = SECTION_RE.match(str(value))
    return match.group(1).upper() if match else None


def normalize_title(value: str) -> str:
    value = re.sub(r"^\s*\d+[A-Z]?(?:\s*\([^)]*\))*\.?\s*", "", value, flags=re.I)
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def build_mapping(source: Path, output: Path) -> pd.DataFrame:
    tables = pd.read_html(source)
    table = next(
        item for item in tables
        if list(item.columns) == ["Indian Penal Code, 1860", "Bharatiya Nyaya Sanhita, 2023"]
    )
    raw_rows: list[dict[str, object]] = []
    for row_number, row in table.iterrows():
        ipc_text = str(row.iloc[0]) if not pd.isna(row.iloc[0]) else ""
        bns_text = str(row.iloc[1]) if not pd.isna(row.iloc[1]) else ""
        ipc = section_number(row.iloc[0])
        bns = section_number(row.iloc[1])
        if not ipc or not bns:
            continue
        raw_rows.append(
            {
                "ipc_section": ipc,
                "bns_section": bns,
                "ipc_source_text": ipc_text,
                "bns_source_text": bns_text,
                "source_row": int(row_number) + 1,
            }
        )
    raw = pd.DataFrame(raw_rows)
    ipc_degree = raw.groupby("ipc_section")["bns_section"].nunique().to_dict()
    bns_degree = raw.groupby("bns_section")["ipc_section"].nunique().to_dict()

    records: list[dict[str, object]] = []
    for (ipc, bns), group in raw.groupby(["ipc_section", "bns_section"], sort=True):
        ipc_n = ipc_degree[ipc]
        bns_n = bns_degree[bns]
        title_changed = any(
            normalize_title(str(a)) != normalize_title(str(b))
            for a, b in zip(group["ipc_source_text"], group["bns_source_text"])
        )
        if ipc_n > 1 and bns_n > 1:
            relationship = "many-to-many"
        elif ipc_n > 1:
            relationship = "one-to-many"
        elif bns_n > 1:
            relationship = "many-to-one"
        elif title_changed:
            relationship = "modified"
        else:
            relationship = "one-to-one"
        bns_text = " | ".join(dict.fromkeys(group["bns_source_text"].astype(str)))
        delayed = "shall not come into force" in bns_text.lower()
        changes: list[str] = []
        if len(group) > 1:
            changes.append("subsection correspondence aggregated; legal review required")
        if title_changed:
            changes.append("source wording differs; statutory requirements may have changed")
        if delayed:
            changes.append("official table notes delayed commencement for a subsection")
        records.append(
            {
                "ipc_section": ipc,
                "bns_section": bns,
                "mapping_relationship": relationship,
                "effective_date": "" if delayed else EFFECTIVE_DATE,
                "source_reference": SOURCE_URL,
                "source_rows": ";".join(str(v) for v in sorted(group["source_row"].unique())),
                "mapping_confidence_category": "official-correspondence-candidate",
                "legal_review_status": "unreviewed",
                "relevant_changes": "; ".join(changes) or "no wording change detected automatically; legal review still required",
                "ipc_source_text": " | ".join(dict.fromkeys(group["ipc_source_text"].astype(str))),
                "bns_source_text": bns_text,
            }
        )
    result = pd.DataFrame(records).sort_values(
        by=["ipc_section", "bns_section"], key=lambda s: s.map(lambda x: (int(re.match(r"\d+", x).group()), x))
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False)
    print(f"wrote {len(result)} candidate correspondence pairs to {output}")
    print(result["mapping_relationship"].value_counts().to_string())
    return result


if __name__ == "__main__":
    build_mapping(
        Path("knowledge/statutes/official/SectionTableBNS.html"),
        Path("knowledge/mappings/ipc_bns_mapping.csv"),
    )

