from pathlib import Path

import pandas as pd


MAPPING = Path("knowledge/mappings/ipc_bns_mapping.csv")


def test_mapping_has_required_traceability_fields():
    frame = pd.read_csv(MAPPING, dtype=str).fillna("")
    required = {
        "ipc_section", "bns_section", "mapping_relationship", "effective_date",
        "source_reference", "mapping_confidence_category", "legal_review_status", "relevant_changes"
    }
    assert required.issubset(frame.columns)
    assert len(frame) > 400
    assert set(frame.legal_review_status) == {"unreviewed"}
    assert frame.source_reference.str.startswith("https://www.ncrb.mha.gov.in/").all()


def test_mapping_supports_non_equivalent_relationships():
    frame = pd.read_csv(MAPPING, dtype=str)
    relationships = set(frame.mapping_relationship)
    assert {"one-to-one", "one-to-many", "many-to-one", "modified"}.issubset(relationships)


def test_known_high_coverage_ipc_mapping_is_source_backed():
    frame = pd.read_csv(MAPPING, dtype=str)
    row = frame[(frame.ipc_section == "302") & (frame.bns_section == "103")]
    assert len(row) == 1
    assert row.iloc[0].legal_review_status == "unreviewed"

