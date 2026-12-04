import json
from pathlib import Path


def test_manifest_files_exist_with_recorded_sizes():
    manifest = json.loads(Path("datasets/processed/raw_dataset_manifest.json").read_text())
    assert len(manifest["files"]) == 9
    for item in manifest["files"]:
        path = Path(item["path"])
        assert path.exists()
        assert path.stat().st_size == item["bytes"]


def test_gated_and_missing_record_sources_are_explicit():
    manifest = json.loads(Path("datasets/processed/raw_dataset_manifest.json").read_text())
    blocked = {item["source_id"] for item in manifest["blocked_sources"]}
    assert {"iltur_huggingface", "ilsic_github"}.issubset(blocked)

