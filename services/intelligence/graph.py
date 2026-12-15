from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx
import pandas as pd
from services.intelligence.statutes import StatutoryCorpus


class LegalKnowledgeGraph:
    """Operational, provenance-preserving graph over verified local legal sources."""

    def __init__(self, mapping_path: Path):
        self.mapping_path = Path(mapping_path)
        self.graph = nx.MultiDiGraph(kb_version="lawguard-kb-2026.12.03")
        self._ingest_mapping()
        corpus = StatutoryCorpus(Path(mapping_path).resolve().parents[1] / "statutes/derived/v3")
        if corpus.records:
            self.graph.graph["kb_version"] = corpus.manifest["version"]
            for record in corpus.records.values():
                node_id = f"{record['code']}:{record['section']}"
                self.graph.add_node(node_id, kind=f"{record['code']}Provision", section=record['section'], title=record['title'],
                                    source_reference=record['source_reference'], text_status=record['text_status'],
                                    version=record['version'], review_status='machine_extracted_unreviewed')
                source_id = 'SOURCE:' + record['source_id']
                self.graph.add_node(source_id, kind='SourceDocument', url=record['source_url'], sha256=record['source_sha256'])
                self.graph.add_edge(node_id, source_id, key='full_text_source', kind='SUPPORTED_BY', source_reference=record['source_reference'], source_pages=record['source_pages'])
                chapter = record.get('chapter')
                if chapter:
                    chapter_id = f"{record['code']}:CHAPTER:{chapter['identifier']}"
                    self.graph.add_node(chapter_id, kind='StatutoryChapter', title=chapter['title'], source_reference=record['chapter_source_reference'])
                    self.graph.add_edge(node_id, chapter_id, kind='IN_CHAPTER', source_reference=record['chapter_source_reference'])
                for component in record['components']:
                    if component['kind'] in {'definition', 'exception', 'exception_provision', 'explanation'}:
                        component_id = f"{node_id}:{component['kind']}:{component['start']}"
                        self.graph.add_node(component_id, kind='ExtractedStatutoryComponent', title=component['text'][:160],
                                            component_kind=component['kind'], source_reference=record['source_reference'],
                                            source_span={'start': component['start'], 'end': component['end']},
                                            review_status='machine_extracted_unreviewed')
                        self.graph.add_edge(node_id, component_id, kind='HAS_EXTRACTED_COMPONENT', source_reference=record['source_reference'])
                for reference in record['cross_references']:
                    for section in reference['targets']:
                        target = f"{record['code']}:{section}"
                        if (record['code'], section) in corpus.records:
                            self.graph.add_edge(node_id, target, key=f"mention:{reference['start']}:{section}", kind='MENTIONS_SECTION_NUMBER',
                                                source_reference=record['source_reference'], source_span=reference,
                                                review_status='unreviewed: may refer to another Act or editorial note')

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

