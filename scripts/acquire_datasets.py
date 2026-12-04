#!/usr/bin/env python3
"""Reproducibly acquire public LawGuard sources and record provenance."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import ssl
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


USER_AGENT = "LawGuard-research/0.1 (+academic reproducibility)"
OFFICIAL_FILES = {
    "ncrb_sankalan": "Index.html",
    "ncrb_ipc_bns_table": "SectionTableBNS.html",
    "bprd_bns_ipc_comparison": "COMPARISON_SUMMARY_BNS_to_IPC.pdf",
}


def request_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60, context=ssl.create_default_context()) as response:
        return json.load(response)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def md5(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, destination: Path, expected_md5: str | None = None) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and (not expected_md5 or md5(destination) == expected_md5):
        print(f"verified existing {destination}")
        return
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".part", delete=False) as tmp:
        temp_path = Path(tmp.name)
        try:
            with urllib.request.urlopen(request, timeout=120, context=ssl.create_default_context()) as response:
                shutil.copyfileobj(response, tmp, length=1024 * 1024)
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise
    if expected_md5 and md5(temp_path) != expected_md5:
        temp_path.unlink(missing_ok=True)
        raise ValueError(f"checksum mismatch for {destination.name}")
    os.replace(temp_path, destination)
    print(f"downloaded {destination} ({destination.stat().st_size:,} bytes)")


def acquire(catalog_path: Path) -> None:
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    retrieved_at = datetime.now(timezone.utc).isoformat()
    manifest: dict[str, Any] = {
        "manifest_version": "1.0.0",
        "generated_at": retrieved_at,
        "catalog_version": catalog["catalog_version"],
        "files": [],
        "blocked_sources": [],
    }
    source_rows: list[dict[str, Any]] = []

    for source in catalog["sources"]:
        row = {
            "source_id": source["id"],
            "source_url": source["landing_url"],
            "retrieved_at": retrieved_at,
            "license": source["license"],
            "version": "",
            "access_status": "accessible",
            "notes": source.get("blocker", ""),
        }
        try:
            if source["kind"] == "zenodo":
                metadata = request_json(source["api_url"])
                out_dir = Path("datasets/raw") / source["id"]
                out_dir.mkdir(parents=True, exist_ok=True)
                metadata_path = out_dir / "zenodo_record.json"
                metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
                row["version"] = metadata.get("doi", source.get("doi", ""))
                requested = set(source["download_files"])
                for item in metadata["files"]:
                    if item["key"] not in requested:
                        continue
                    expected = item["checksum"].split(":", 1)[1]
                    target = out_dir / item["key"]
                    download(item["links"]["self"], target, expected)
                    manifest["files"].append(
                        {
                            "source_id": source["id"],
                            "path": str(target),
                            "source_url": item["links"]["self"],
                            "bytes": target.stat().st_size,
                            "published_checksum": item["checksum"],
                            "sha256": sha256(target),
                            "license": source["license"],
                            "retrieved_at": retrieved_at,
                        }
                    )
            elif source["kind"] in {"metadata_only_gated", "github_code_metadata"}:
                metadata = request_json(source["api_url"])
                out_dir = Path("datasets/raw/source_metadata")
                out_dir.mkdir(parents=True, exist_ok=True)
                metadata_path = out_dir / f"{source['id']}.json"
                metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
                row["version"] = str(metadata.get("sha") or metadata.get("pushed_at") or "")
                row["access_status"] = "metadata_only"
                manifest["blocked_sources"].append(
                    {"source_id": source["id"], "reason": source.get("blocker", "records not requested")}
                )
            elif source["kind"] == "official_legal_source":
                target = Path("knowledge/statutes/official") / OFFICIAL_FILES[source["id"]]
                download(source["landing_url"], target)
                manifest["files"].append(
                    {
                        "source_id": source["id"],
                        "path": str(target),
                        "source_url": source["landing_url"],
                        "bytes": target.stat().st_size,
                        "published_checksum": None,
                        "sha256": sha256(target),
                        "license": source["license"],
                        "retrieved_at": retrieved_at,
                    }
                )
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            row["access_status"] = "failed"
            row["notes"] = f"{row['notes']} {type(exc).__name__}: {exc}".strip()
            manifest["blocked_sources"].append({"source_id": source["id"], "reason": row["notes"]})
        source_rows.append(row)

    output_dir = Path("datasets/processed")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "raw_dataset_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    with (output_dir / "dataset_sources.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(source_rows[0]))
        writer.writeheader()
        writer.writerows(source_rows)
    print(f"wrote {len(manifest['files'])} file entries and {len(source_rows)} source entries")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, default=Path("configs/sources.json"))
    args = parser.parse_args()
    acquire(args.catalog)


if __name__ == "__main__":
    main()

