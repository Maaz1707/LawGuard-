#!/usr/bin/env python3
"""Local synthetic performance probe. Produces engineering timings, not research accuracy."""
from __future__ import annotations
import json, statistics, sys, time, tracemalloc, urllib.request
from pathlib import Path
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.inference.registry import ModelRegistry
from services.intelligence.graph import LegalKnowledgeGraph
from services.intelligence.retrieval import StatutoryRetriever

ROOT = Path(__file__).resolve().parents[1]
TEXT = "On 15 June 2024, a person allegedly threatened another person and caused an injury at Mumbai."


def timed(call, iterations=20):
    values=[]
    for _ in range(iterations):
        start=time.perf_counter(); call(); values.append((time.perf_counter()-start)*1000)
    ordered=sorted(values)
    return {"iterations":iterations,"mean_ms":statistics.mean(values),"median_ms":statistics.median(values),"p95_ms":ordered[max(0,int(.95*len(ordered))-1)],"min_ms":min(values),"max_ms":max(values)}


def main():
    process=psutil.Process(); baseline=process.memory_info().rss; tracemalloc.start(); start=time.perf_counter()
    backend=ModelRegistry(ROOT,ROOT/"configs/phase2.json").load("sklearn_tfidf")
    model_load_ms=(time.perf_counter()-start)*1000; after_model=process.memory_info().rss
    backend.predict([TEXT],explain=False)
    inference=timed(lambda:backend.predict([TEXT],explain=False),30)
    graph=LegalKnowledgeGraph(ROOT/"knowledge/mappings/ipc_bns_mapping.csv"); retriever=StatutoryRetriever(ROOT/"knowledge/mappings/ipc_bns_mapping.csv")
    graph_query=timed(lambda:graph.search("302",limit=20),50); retrieval=timed(lambda:retriever.search(TEXT,limit=5),30)
    frontend=None
    try: frontend=timed(lambda:urllib.request.urlopen("http://127.0.0.1:3000/",timeout=5).read(),10)
    except Exception as exc: frontend={"unavailable":str(exc)}
    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    artifact=ROOT/"artifacts/tfidf_logreg/model.joblib"; calibration=ROOT/"artifacts/tfidf_logreg_calibrated/calibration.joblib"
    report={"version":"3.0.0","generated_at_utc":__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),"fixture":"explicitly synthetic latency narrative","hardware":{"logical_cpu":psutil.cpu_count(),"ram_bytes":psutil.virtual_memory().total,"gpu":"unavailable"},"model":{"load_ms":model_load_ms,"warm_single_record_inference":inference,"base_artifact_bytes":artifact.stat().st_size,"calibration_artifact_bytes":calibration.stat().st_size,"rss_growth_bytes":after_model-baseline},"retrieval":retrieval,"graph_query":graph_query,"frontend_root_http":frontend,"process_rss_bytes":process.memory_info().rss,"python_tracemalloc_peak_bytes":peak,"limitations":"Local idle measurements on this 3-vCPU environment; not a concurrency or production load test."}
    path=ROOT/"reports/phase3_performance.json";path.write_text(json.dumps(report,indent=2),encoding="utf-8");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
