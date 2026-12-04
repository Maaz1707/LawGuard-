from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx
import pandas as pd


class LegalKnowledgeGraph:
    """Operational, provenance-preserving graph over verified local legal sources."""

    def __init__(self, mapping_path: Path):
        self.mapping_path = Path(mapping_path)
        self.graph = nx.MultiDiGraph(kb_version="lawguard-kb-2026.12.03")
        self._ingest_mapping()

    def _ingest_mapping(self) -> None:
        frame = pd.read_csv(self.mapping_path, dtype=str).fillna("")
        for row in frame.to_dict("records"):
            ipc_id, bns_id = f"IPC:{row['ipc_section']}", f"BNS:{row['bns_section']}"
            source_id = "SOURCE:NCRB_IPC_BNS_TABLE"
            self.graph.add_node(ipc_id, kind="IPCProvision", section=row["ipc_section"], title=row["ipc_source_text"], review_status="source_record")
            self.graph.add_node(bns_id, kind="BNSProvision", section=row["bns_section"], title=row["bns_source_text"], review_status="candidate_unreviewed")
            self.graph.add_node(source_id, kind="SourceDocument", url=row["source_reference"], authority="NCRB", licence="not-stated")
            self.graph.add_edge(
                ipc_id, bns_id, key=f"correspondence:{row['source_rows']}", kind="CORRESPONDS_TO",
                relationship=row["mapping_relationship"], effective_date=row["effective_date"],
                review_status=row["legal_review_status"], source_reference=row["source_reference"],
                source_rows=row["source_rows"], relevant_changes=row["relevant_changes"],
            )
            self.graph.add_edge(ipc_id, source_id, key=f"source-ipc:{row['source_rows']}", kind="SUPPORTED_BY", source_rows=row["source_rows"])
            self.graph.add_edge(bns_id, source_id, key=f"source-bns:{row['source_rows']}", kind="SUPPORTED_BY", source_rows=row["source_rows"])

    def search(self, query: str, kind: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        needle = query.casefold().strip()
        results = []
        for node_id, data in self.graph.nodes(data=True):
            if kind and data.get("kind") != kind:
                continue
            haystack = " ".join(str(data.get(key, "")) for key in ["section", "title", "url"]).casefold()
            if needle in haystack:
                results.append({"id": node_id, **data})
        return results[:limit]

    def neighbors(self, node_id: str, relationship: str | None = None) -> dict[str, Any]:
        if node_id not in self.graph:
            raise KeyError(node_id)
        edges = []
        for source, target, key, data in self.graph.edges(node_id, keys=True, data=True):
            if relationship and data.get("kind") != relationship:
                continue
            edges.append({"source": source, "target": target, "key": key, **data})
        return {"node": {"id": node_id, **self.graph.nodes[node_id]}, "edges": edges}

    def version_aware_correspondence(self, ipc_section: str, event_date: str | None = None) -> list[dict[str, Any]]:
        node_id = f"IPC:{ipc_section.upper()}"
        if node_id not in self.graph:
            return []
        output = []
        for _, target, _, data in self.graph.edges(node_id, keys=True, data=True):
            if data.get("kind") != "CORRESPONDS_TO":
                continue
            output.append({"target": target, "event_date": event_date, **data})
        return output

    def integrity_report(self) -> dict[str, Any]:
        correspondence = [data for *_, data in self.graph.edges(keys=True, data=True) if data.get("kind") == "CORRESPONDS_TO"]
        missing_provenance = sum(not item.get("source_reference") for item in correspondence)
        illegal_validations = sum(item.get("review_status") == "legally_validated" for item in correspondence)
        return {
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "correspondence_edges": len(correspondence),
            "missing_provenance": missing_provenance,
            "legally_validated_edges": illegal_validations,
            "valid": missing_provenance == 0,
        }

    def export_json(self, path: Path) -> None:
        payload = nx.node_link_data(self.graph, edges="edges")
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

