from __future__ import annotations

import json
import os
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ml.inference.registry import ModelRegistry
from ml.privacy.redaction import PrivacyRedactor
from services.api.knowledge import MappingRepository, StatutoryRuleEngine
from services.api.review_store import ReviewAuthorizationError, ReviewerRegistry, ReviewStore
from services.api.schemas import AnalyzeRequest, AnnotationReviewRequest, MappingReviewRequest
from services.api.service import HybridLegalService
from services.api.database import initialize_database


ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "apps/web"
CONFIG_PATH = ROOT / "configs/phase2.json"
PHASE3_CONFIG = json.loads((ROOT / "configs/phase3.json").read_text(encoding="utf-8"))
RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


@lru_cache(maxsize=1)
def context():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    registry = ReviewerRegistry(ROOT / config["reviewer_registry"])
    store = ReviewStore(ROOT / config["review_database"], registry)
    backend = ModelRegistry(ROOT, CONFIG_PATH).load("sklearn_tfidf")
    mappings = MappingRepository(ROOT / config["mapping_path"], store)
    rules = StatutoryRuleEngine(ROOT / "knowledge/statutes/conditions-v1.json")
    service = HybridLegalService(backend, mappings, rules, store, int(config["max_api_predictions"]))
    return config, registry, store, service


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    if os.environ.get("LAWGUARD_WARM_MODEL", "1") == "1":
        _, _, _, service = context()
        service.backend.predict(["LawGuard model warm-up narrative for local inference only."], explain=False)
    yield


app = FastAPI(
    title="LawGuard Research Platform API",
    version="3.0.0",
    description="Evidence-grounded research decision support. IPC predictions and BNS candidates require qualified human review.",
    docs_url="/api/docs",
    redoc_url=None,
    lifespan=lifespan,
)


@app.middleware("http")
async def security_headers(request, call_next):
    request.state.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    client = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = RATE_BUCKETS[client]
    window = int(PHASE3_CONFIG["rate_limit_window_seconds"])
    while bucket and bucket[0] <= now - window:
        bucket.popleft()
    if len(bucket) >= int(PHASE3_CONFIG["rate_limit_requests"]):
        return JSONResponse(
            status_code=429,
            content={"error": {"code": "RATE_LIMITED", "message": "request rate limit exceeded"}, "request_id": request.state.request_id},
            headers={"Retry-After": str(window)},
        )
    bucket.append(now)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'"
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["Permissions-Policy"] = "camera=(), geolocation=(), microphone=(self)"
    return response


@app.exception_handler(HTTPException)
async def structured_http_error(request: Request, exc: HTTPException):
    detail = exc.detail
    if isinstance(detail, dict):
        code = detail.get("code", "REQUEST_ERROR")
        message = detail.get("message", str(detail))
        extra = {key: value for key, value in detail.items() if key not in {"code", "message"}}
    else:
        code = {
            400: "BAD_REQUEST", 401: "UNAUTHENTICATED", 403: "FORBIDDEN", 404: "NOT_FOUND",
            409: "CONFLICT", 422: "VALIDATION_ERROR", 503: "SERVICE_UNAVAILABLE", 504: "TIMEOUT",
        }.get(exc.status_code, "REQUEST_ERROR")
        message = str(detail)
        extra = {}
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": detail, "error": {"code": code, "message": message, **extra}, "request_id": getattr(request.state, "request_id", None)},
        headers=exc.headers,
    )


@app.get("/v1/system/status")
def system_status():
    _, registry, store, service = context()
    return {
        "phase": 2,
        "model_backend": service.backend.model_id,
        "model_target": "IPC",
        "candidate_bns_mapping_status": "unreviewed unless an authorized local review says otherwise",
        "legally_validated_mapping_count": sum(
            item["status"] == "legally_validated" for item in store.list_mapping_reviews(10_000)
        ),
        "active_qualified_reviewers": registry.active_count,
        "publication_gate": "blocked pending human privacy review",
        "transformer_status": "workflow available; no trained transformer checkpoint integrated",
    }


@app.post("/v1/analyze")
def analyze(request: AnalyzeRequest):
    _, registry, _, service = context()
    if request.verified_facts:
        try:
            registry.require(request.fact_verifier_id or "", "can_validate_annotation")
        except ReviewAuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
    return service.analyze(
        request.narrative,
        event_date=request.event_date.isoformat() if request.event_date else None,
        verified_facts=request.verified_facts,
    )


@app.get("/v1/reviews/mappings")
def list_mapping_reviews(limit: int = Query(default=100, ge=1, le=1000)):
    _, _, store, _ = context()
    return {"reviews": store.list_mapping_reviews(limit), "count": len(store.list_mapping_reviews(limit))}


@app.get("/v1/mappings/candidates")
def list_mapping_candidates(offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100)):
    _, _, _, service = context()
    return service.mappings.list_candidates(offset, limit)


@app.post("/v1/reviews/mappings")
def submit_mapping_review(request: MappingReviewRequest):
    _, _, store, service = context()
    if not service.mappings.has_pair(request.ipc_section, request.bns_section):
        raise HTTPException(status_code=400, detail="mapping pair is not present in the official-source correspondence database")
    try:
        return store.submit_mapping_review(**request.model_dump())
    except ReviewAuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def benchmark_candidates() -> list[dict]:
    path = ROOT / "datasets/benchmark/lawguard_bench_candidates.jsonl"
    redactor = PrivacyRedactor()
    output = []
    if not path.exists():
        return output
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            item = json.loads(line)
            item["narrative"], findings = redactor.redact(item["narrative"])
            item["phase2_privacy_finding_count"] = len(findings)
            output.append(item)
    return output


@app.get("/v1/annotations/candidates")
def list_annotation_candidates(offset: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=50)):
    _, _, store, _ = context()
    candidates = benchmark_candidates()
    page = candidates[offset : offset + limit]
    for item in page:
        item["latest_review"] = store.latest_annotation_review(item["record_id"])
    return {"total": len(candidates), "offset": offset, "limit": limit, "records": page}


@app.post("/v1/annotations/review")
def submit_annotation_review(request: AnnotationReviewRequest):
    _, _, store, _ = context()
    if request.record_id not in {item["record_id"] for item in benchmark_candidates()}:
        raise HTTPException(status_code=400, detail="record is not present in the local benchmark candidate queue")
    payload = request.model_dump()
    try:
        return store.submit_annotation_review(
            request.record_id, request.status, request.reviewer_id, payload
        )
    except ReviewAuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


from services.api.v3 import router as v3_router
app.include_router(v3_router)
app.mount("/assets", StaticFiles(directory=WEB), name="assets")

