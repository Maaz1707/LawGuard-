from __future__ import annotations

import asyncio
import csv
import hashlib
import json
import os
import re
import shutil
import uuid
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path

import psutil
from ml.privacy.redaction import PrivacyRedactor
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from services.api.audit import record_audit
from services.api.auth import create_token, current_user, hash_password, require_roles, verify_password
from services.api.database import get_db, transaction
from services.api.models import (
    Analysis, AuditEvent, BenchmarkAnnotationRecord, Case, ClarificationResponse,
    ClarificationSession, Document, ModelVersion, ReviewDecision, StatutoryRuleVersion, User,
)
from services.api.v3_schemas import (
    BenchmarkReviewRequest, BootstrapRequest, CaseCreateRequest, CaseReviewRequest, CaseUpdateRequest,
    ClarificationResponseRequest, CounterfactualCompareRequest, LoginRequest, MappingReviewRequestV3,
    RuleCreateRequest, RuleReviewRequest, UserCreateRequest,
)
from services.intelligence.clarification import rank_questions, stopping_decision
from services.intelligence.contradiction import ContradictionDetector
from services.intelligence.extraction import AllegationExtractor
from services.intelligence.explanations import grounded_explanation
from services.intelligence.graph import LegalKnowledgeGraph
from services.intelligence.ingestion import IngestionError, UnsupportedCapability, extract_document, safe_filename
from services.intelligence.language import identify_language
from services.intelligence.reasoning import evaluate_rule, validate_rule
from services.intelligence.retrieval import StatutoryRetriever
from services.intelligence.temporal import assess_temporal_application
from services.intelligence.statutes import assess_reading
from services.intelligence.uncertainty import decide


ROOT = Path(__file__).resolve().parents[2]
router = APIRouter(prefix="/api/v3")


@lru_cache(maxsize=1)
def phase2_context():
    from services.api.app import context
    return context()


@lru_cache(maxsize=1)
def intelligence_services():
    mapping = ROOT / "knowledge/mappings/ipc_bns_mapping.csv"
    return LegalKnowledgeGraph(mapping), StatutoryRetriever(mapping), AllegationExtractor(), ContradictionDetector()


def request_id(request: Request) -> str:
    return getattr(request.state, "request_id", str(uuid.uuid4()))


def case_for_user(db: Session, case_id: str, user: User, write: bool = False) -> Case:
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="case not found")
    if case.owner_id != user.id and user.role not in {"admin", "reviewer"}:
        raise HTTPException(status_code=403, detail="case access denied")
    if write and case.owner_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="case modification denied")
    return case


def case_dict(case: Case, include_narrative: bool = True) -> dict:
    payload = {
        "id": case.id, "owner_id": case.owner_id, "title": case.title, "language": case.language,
        "event_date": case.event_date.isoformat() if case.event_date else None,
        "filing_date": case.filing_date.isoformat() if case.filing_date else None,
        "status": case.status, "created_at": case.created_at.isoformat(), "updated_at": case.updated_at.isoformat(),
    }
    if include_narrative:
        payload["narrative"] = case.narrative_redacted
    return payload


@router.post("/auth/bootstrap", status_code=201)
def bootstrap(payload: BootstrapRequest, request: Request, db: Session = Depends(get_db)):
    if os.environ.get("LAWGUARD_ALLOW_BOOTSTRAP", "1") != "1":
        raise HTTPException(status_code=403, detail="bootstrap is disabled")
    if db.scalar(select(func.count(User.id))) > 0:
        raise HTTPException(status_code=409, detail="bootstrap administrator already exists")
    try:
        user = User(email=payload.email.casefold(), display_name=payload.display_name, password_hash=hash_password(payload.password), role="admin")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    with transaction(db):
        db.add(user); db.flush()
        record_audit(db, request_id(request), "auth.bootstrap", "user", user.id, user.id)
    return {"access_token": create_token(user), "token_type": "bearer", "user": {"id": user.id, "email": user.email, "role": user.role}}


@router.post("/auth/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.casefold(), User.is_active.is_(True)))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid credentials")
    with transaction(db):
        record_audit(db, request_id(request), "auth.login", "user", user.id, user.id)
    return {"access_token": create_token(user), "token_type": "bearer", "expires_in": 3600, "user": {"id": user.id, "email": user.email, "display_name": user.display_name, "role": user.role}}


@router.post("/auth/guest", status_code=201)
def guest_session(request: Request, db: Session = Depends(get_db)):
    if os.environ.get("LAWGUARD_GUEST_ACCESS", "1") != "1":
        raise HTTPException(status_code=403, detail="Guest access is disabled")
    guest_id = uuid.uuid4().hex
    user = User(email=f"guest-{guest_id}@guest.invalid", display_name="Guest visitor", role="analyst", password_hash="disabled-guest-password")
    with transaction(db):
        db.add(user); db.flush()
        record_audit(db, request_id(request), "auth.guest", "user", user.id, user.id)
    return {"access_token": create_token(user), "token_type": "bearer"}


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "display_name": user.display_name, "role": user.role}


@router.post("/admin/users", status_code=201)
def create_user(payload: UserCreateRequest, request: Request, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email.casefold())):
        raise HTTPException(status_code=409, detail="email already exists")
    user = User(
        email=payload.email.casefold(), display_name=payload.display_name,
        password_hash=hash_password(payload.password), role=payload.role,
        qualification_reference=payload.qualification_reference,
    )
    with transaction(db):
        db.add(user); db.flush(); record_audit(db, request_id(request), "user.create", "user", admin.id, user.id, details={"role": user.role})
    return {"id": user.id, "email": user.email, "role": user.role}


@router.get("/admin/users")
def list_users(admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    return {"items": [{"id": u.id, "email": u.email, "display_name": u.display_name, "role": u.role, "is_active": u.is_active} for u in db.scalars(select(User).order_by(User.created_at.desc())).all()]}


@router.post("/cases", status_code=201)
def create_case(payload: CaseCreateRequest, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _, _, _, phase2 = phase2_context()
    redacted, findings = phase2.redactor.redact(payload.narrative)
    language = payload.language or identify_language(redacted)["language"]
    case = Case(
        owner_id=user.id, title=payload.title, narrative_original=payload.narrative,
        narrative_redacted=redacted, language=language, event_date=payload.event_date,
        filing_date=payload.filing_date,
    )
    with transaction(db):
        db.add(case); db.flush(); record_audit(db, request_id(request), "case.create", "case", user.id, case.id, details={"privacy_findings": len(findings)})
    return case_dict(case)


@router.get("/cases")
def list_cases(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    sort: str = Query("updated_desc", pattern="^(updated_desc|updated_asc|created_desc)$"),
    user: User = Depends(current_user), db: Session = Depends(get_db),
):
    query = select(Case)
    if user.role not in {"admin", "reviewer"}:
        query = query.where(Case.owner_id == user.id)
    order = Case.updated_at.asc() if sort == "updated_asc" else (Case.created_at.desc() if sort == "created_desc" else Case.updated_at.desc())
    query = query.order_by(order).offset((page - 1) * page_size).limit(page_size)
    items = db.scalars(query).all()
    return {"page": page, "page_size": page_size, "items": [case_dict(item, include_narrative=False) for item in items]}


@router.get("/cases/{case_id}")
def get_case(case_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return case_dict(case_for_user(db, case_id, user))


@router.patch("/cases/{case_id}")
def update_case(case_id: str, payload: CaseUpdateRequest, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    case = case_for_user(db, case_id, user, write=True)
    values = payload.model_dump(exclude_unset=True)
    if "narrative" in values:
        _, _, _, phase2 = phase2_context(); redacted, _ = phase2.redactor.redact(values.pop("narrative")); case.narrative_original = payload.narrative; case.narrative_redacted = redacted
    for key, value in values.items(): setattr(case, key, value)
    with transaction(db): record_audit(db, request_id(request), "case.update", "case", user.id, case.id)
    return case_dict(case)


@router.delete("/cases/{case_id}", status_code=204)
def delete_case(case_id: str, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    case = case_for_user(db, case_id, user, write=True)
    storage = ROOT / "datasets/annotations/uploads" / case.id
    with transaction(db):
        record_audit(db, request_id(request), "case.delete", "case", user.id, case.id); db.delete(case)
    if storage.exists(): shutil.rmtree(storage)


@router.post("/cases/{case_id}/documents", status_code=201)
async def upload_document(
    case_id: str, request: Request, file: UploadFile = File(...),
    user: User = Depends(current_user), db: Session = Depends(get_db),
):
    case_for_user(db, case_id, user, write=True)
    data = await file.read(10 * 1024 * 1024 + 1)
    try:
        extracted = await run_in_threadpool(extract_document, data, file.content_type or "application/octet-stream", file.filename or "upload")
        status_value = "extracted"
    except UnsupportedCapability as exc:
        raise HTTPException(status_code=422, detail={"code": "CAPABILITY_UNAVAILABLE", "message": str(exc)}) from exc
    except IngestionError as exc:
        raise HTTPException(status_code=400, detail={"code": "INVALID_DOCUMENT", "message": str(exc)}) from exc
    upload_dir = ROOT / "datasets/annotations/uploads" / case_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4()}-{safe_filename(file.filename or 'upload')}"
    path = upload_dir / stored_name
    path.write_bytes(data)
    document = Document(
        case_id=case_id, filename=extracted["filename"], media_type=extracted["media_type"], sha256=extracted["sha256"],
        byte_size=extracted["byte_size"], storage_path=str(path.relative_to(ROOT)), extraction_status=status_value,
        original_text=extracted["original_text"], transformed_text=extracted["transformed_text"], language=extracted["language"]["language"],
    )
    with transaction(db):
        db.add(document); db.flush(); record_audit(db, request_id(request), "document.upload", "document", user.id, document.id, details={"media_type": document.media_type, "bytes": document.byte_size})
    return {"id": document.id, "filename": document.filename, "status": document.extraction_status, "language": extracted["language"], "sha256": document.sha256}


@router.get("/cases/{case_id}/documents")
def list_documents(case_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    case_for_user(db, case_id, user)
    documents = db.scalars(select(Document).where(Document.case_id == case_id).order_by(Document.created_at.desc())).all()
    return {"items": [{
        "id": item.id, "filename": item.filename, "media_type": item.media_type,
        "sha256": item.sha256, "byte_size": item.byte_size, "extraction_status": item.extraction_status,
        "language": item.language, "transformed_text": item.transformed_text,
        "created_at": item.created_at.isoformat(),
    } for item in documents]}


@router.post("/cases/{case_id}/analyze", status_code=201)
async def analyze_case(case_id: str, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    case = case_for_user(db, case_id, user)
    graph, retriever, extractor, contradiction_detector = intelligence_services()
    language = identify_language(case.narrative_redacted)
    if language["serving_model_compatible"]:
        _, _, _, phase2 = phase2_context()
        try:
            base_result = await asyncio.wait_for(
                run_in_threadpool(phase2.analyze, case.narrative_redacted, case.event_date.isoformat() if case.event_date else None, None),
                timeout=30,
            )
        except asyncio.TimeoutError as exc:
            raise HTTPException(status_code=504, detail="model inference timed out") from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail="model inference unavailable") from exc
    else:
        base_result = {"model": {"model_id": "not-run-language-incompatible", "target_legal_code": "IPC"}, "ipc_model_predictions": [], "candidate_bns_mappings": [], "legally_reviewed_bns_recommendations": [], "missing_information": [], "clarification_questions": [], "contradictions": []}
    # Phase 2 produces a transient response ID. Phase 3 persists its own Analysis ID,
    # which is the only identifier returned to review and clarification workflows.
    base_result.pop("analysis_id", None)
    extracted = extractor.extract(case.narrative_redacted)
    documents = db.scalars(select(Document).where(Document.case_id == case.id, Document.extraction_status == "extracted")).all()
    extracted_documents = [extracted] + [extractor.extract(item.transformed_text or "", item.id) for item in documents]
    contradictions = contradiction_detector.detect(extracted_documents)
    event_dates = []
    for item in extracted["dates"]:
        if item["value"]:
            try: event_dates.append(datetime.fromisoformat(item["value"]).date())
            except ValueError: pass
    if case.event_date and case.event_date not in event_dates: event_dates.append(case.event_date)
    temporal = assess_temporal_application(event_dates, case.filing_date)
    event_date_filter = case.event_date.isoformat() if case.event_date else None
    retrieved = retriever.search(case.narrative_redacted, event_date=event_date_filter, limit=5)
    independent = [*retriever.search(case.narrative_redacted, code="IPC", event_date=event_date_filter, limit=5),
                   *retriever.search(case.narrative_redacted, code="BNS", event_date=event_date_filter, limit=5)]
    independent_readings = [assess_reading(item, case.narrative_redacted, event_date_filter) for item in independent]
    # Always ground displayed model predictions in their exact indexed statutory entry.
    # Semantic retrieval remains useful context but must not displace the predicted provision itself.
    exact_predictions = []
    for prediction in base_result["ipc_model_predictions"]:
        match = re.search(r"\b(\d+[A-Z]?)\b", prediction.get("ipc_label", ""), re.I)
        exact = retriever.get_provision("IPC", match.group(1)) if match else None
        if exact:
            exact_predictions.append({**exact, "hybrid_score": None, "event_date_filter": event_date_filter, "retrieval_basis": "exact_model_prediction"})
    seen_documents = set()
    retrieved = [item for item in [*exact_predictions, *retrieved] if not (item["document_id"] in seen_documents or seen_documents.add(item["document_id"]))][:10]
    gaps = [{"key": key, "temporal": key == "event_date", "uncertainty": 1.0} for key in extracted["missing_information"]]
    gaps.extend({"key": f"contradiction:{index}", "question": "Can the differing accounts be clarified without assuming which is correct?", "contradiction": True, "uncertainty": 1.0} for index, _ in enumerate(contradictions))
    seen_hints = set()
    for reading in independent_readings:
        for hint in reading["reading_hints"]:
            if hint["status"] == "UNKNOWN" and hint["key"] not in seen_hints:
                gaps.append({"key": "statutory_hint:" + hint["key"], "question": hint["question"], "uncertainty": .5})
                seen_hints.add(hint["key"])
    questions = rank_questions(gaps)
    decision = decide(
        base_result["ipc_model_predictions"], extracted["missing_information"], base_result["candidate_bns_mappings"],
        statutory_conditions_available=False, source_available=bool(retrieved), language_supported=language["serving_model_compatible"],
    )
    result = {
        **base_result, "structured_allegations": extracted, "potential_contradictions": contradictions,
        "temporal_assessment": temporal, "retrieved_statutes": [
            {**item, "explanation": retriever.deterministic_explanation(item), "citation_verified": retriever.verify_citation(item["document_id"], item["source_reference"])} for item in retrieved
        ],
        "clarification_questions": questions, "uncertainty_decision": decision, "language_assessment": language,
        "graph_version": graph.graph.graph["kb_version"],
        "independent_statutory_suggestions": [
            {**item, "citation_verified": retriever.verify_citation(item["document_id"], item["source_reference"]),
             "reading_assistance": reading, "legal_status": "unreviewed reference candidate, not a model prediction or legal recommendation"}
            for item, reading in zip(independent, independent_readings)
        ],
    }
    analysis = Analysis(case_id=case.id, model_id=base_result["model"]["model_id"], knowledge_version=graph.graph.graph["kb_version"], result=result, decision=decision["decision"])
    case.status = "clarification" if questions else "analysed"
    with transaction(db):
        db.add(analysis); db.flush(); record_audit(db, request_id(request), "analysis.create", "analysis", user.id, analysis.id, details={"decision": decision["decision"]})
    return {"analysis_id": analysis.id, **result}


@router.get("/cases/{case_id}/analyses")
def list_analyses(case_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    case_for_user(db, case_id, user)
    items = db.scalars(select(Analysis).where(Analysis.case_id == case_id).order_by(Analysis.created_at.desc())).all()
    return {"items": [{"id": item.id, "model_id": item.model_id, "decision": item.decision, "created_at": item.created_at.isoformat(), "result": item.result} for item in items]}


@router.post("/cases/{case_id}/explanation")
def explain_case(case_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    case = case_for_user(db, case_id, user)
    analysis = db.scalar(select(Analysis).where(Analysis.case_id == case_id).order_by(Analysis.created_at.desc()))
    if not analysis: raise HTTPException(status_code=409, detail="case must be analysed before explanation")
    return grounded_explanation(case.narrative_redacted, analysis.result.get("retrieved_statutes", []))


@router.post("/cases/{case_id}/clarifications", status_code=201)
def create_clarification(case_id: str, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    case_for_user(db, case_id, user)
    latest = db.scalar(select(Analysis).where(Analysis.case_id == case_id).order_by(Analysis.created_at.desc()))
    if not latest:
        raise HTTPException(status_code=409, detail="case must be analysed before clarification")
    questions = latest.result.get("clarification_questions", [])
    session = ClarificationSession(case_id=case_id, asked_questions=questions, remaining_gaps=latest.result.get("structured_allegations", {}).get("missing_information", []))
    with transaction(db):
        db.add(session); db.flush(); record_audit(db, request_id(request), "clarification.create", "clarification_session", user.id, session.id)
    return {"id": session.id, "status": session.status, "questions": questions, "stopping": stopping_decision(session.remaining_gaps, 0)}


@router.post("/clarifications/{session_id}/responses", status_code=201)
def answer_clarification(session_id: str, payload: ClarificationResponseRequest, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    session = db.get(ClarificationSession, session_id)
    if not session: raise HTTPException(status_code=404, detail="clarification session not found")
    case_for_user(db, session.case_id, user)
    if payload.question_id not in {item["question_id"] for item in session.asked_questions}:
        raise HTTPException(status_code=400, detail="question is not part of this session")
    response = ClarificationResponse(session_id=session.id, question_id=payload.question_id, response=payload.response, validated=True)
    session.remaining_gaps = [gap for gap in session.remaining_gaps if gap != next((item["gap_key"] for item in session.asked_questions if item["question_id"] == payload.question_id), None)]
    existing = db.scalar(select(func.count(ClarificationResponse.id)).where(ClarificationResponse.session_id == session.id))
    stopping = stopping_decision(session.remaining_gaps, existing + 1)
    if stopping["stop"]: session.status = "completed"
    with transaction(db):
        db.add(response); record_audit(db, request_id(request), "clarification.respond", "clarification_session", user.id, session.id)
    return {"session_id": session.id, "status": session.status, "remaining_gaps": session.remaining_gaps, "stopping": stopping}


@router.get("/knowledge/search")
def knowledge_search(q: str = Query(min_length=1, max_length=500), kind: str | None = None, limit: int = Query(20, ge=1, le=100), user: User = Depends(current_user)):
    graph, _, _, _ = intelligence_services(); return {"items": graph.search(q, kind, limit), "knowledge_version": graph.graph.graph["kb_version"]}


@router.get("/knowledge/nodes/{node_id:path}")
def knowledge_node(node_id: str, relationship: str | None = None, user: User = Depends(current_user)):
    graph, _, _, _ = intelligence_services()
    try: return graph.neighbors(node_id, relationship)
    except KeyError as exc: raise HTTPException(status_code=404, detail="knowledge node not found") from exc


@router.get("/knowledge/integrity")
def knowledge_integrity(user: User = Depends(current_user)):
    graph, _, _, _ = intelligence_services(); return graph.integrity_report()


@router.get("/retrieval/search")
def retrieval_search(q: str = Query(min_length=1, max_length=5000), code: str | None = Query(None, pattern="^(IPC|BNS)$"), event_date: date | None = None, limit: int = Query(10, ge=1, le=50), user: User = Depends(current_user)):
    _, retriever, _, _ = intelligence_services(); items = retriever.search(q, code, event_date.isoformat() if event_date else None, limit)
    return {"items": [{**item, "explanation": retriever.deterministic_explanation(item), "citation_verified": retriever.verify_citation(item["document_id"], item["source_reference"])} for item in items]}


@router.get("/statutes/status")
def statutory_status(user: User = Depends(current_user)):
    return intelligence_services()[1].corpus.status()


@router.get("/statutes/{code}/{section}")
def statutory_section(code: str, section: str, event_date: date | None = None, version: str | None = None, user: User = Depends(current_user)):
    from services.intelligence.statutes import temporal_status
    corpus = intelligence_services()[1].corpus
    if code not in {"IPC", "BNS"} or not re.fullmatch(r"\d+[A-Z]*", section):
        raise HTTPException(status_code=422, detail="Use IPC or BNS and a section identifier such as 106 or 376AB")
    item = corpus.get(code, section)
    if version == "older" and code == "IPC":
        path = corpus.path / "ipc_older_statutes.jsonl"
        if path.exists():
            raw = path.read_bytes()
            expected = corpus.manifest.get("secondary_historical_version", {}).get("sha256")
            if hashlib.sha256(raw).hexdigest() != expected:
                raise HTTPException(status_code=503, detail="Historical snapshot integrity check failed")
            item = next((json.loads(line) for line in raw.splitlines() if json.loads(line)["section"] == section), None)
    elif version not in {None, "primary"}:
        raise HTTPException(status_code=422, detail="Supported snapshot versions: primary; older for IPC")
    if not item:
        raise HTTPException(status_code=404, detail="Section text unavailable in the selected official snapshot")
    return {**item, "temporal": temporal_status(item, event_date.isoformat() if event_date else None),
            "legal_applicability": "NOT_DETERMINED", "qualified_approval": False}


@router.post("/rules", status_code=201)
def create_rule(payload: RuleCreateRequest, request: Request, author: User = Depends(require_roles("reviewer", "admin")), db: Session = Depends(get_db)):
    errors = validate_rule(payload.rule)
    if errors: raise HTTPException(status_code=422, detail={"code": "INVALID_RULE", "errors": errors})
    latest = db.scalar(select(func.max(StatutoryRuleVersion.version)).where(StatutoryRuleVersion.bns_section == payload.bns_section)) or 0
    rule = StatutoryRuleVersion(bns_section=payload.bns_section, version=latest + 1, rule=payload.rule, author_id=author.id, source_reference=payload.source_reference, effective_from=payload.effective_from, review_status="draft")
    with transaction(db): db.add(rule); db.flush(); record_audit(db, request_id(request), "rule.create", "statutory_rule", author.id, rule.id)
    return {"id": rule.id, "bns_section": rule.bns_section, "version": rule.version, "review_status": rule.review_status}


@router.get("/rules")
def list_rules(page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200), review_status: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(StatutoryRuleVersion)
    if review_status: query = query.where(StatutoryRuleVersion.review_status == review_status)
    rules = db.scalars(query.order_by(StatutoryRuleVersion.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"page": page, "page_size": page_size, "items": [{
        "id": item.id, "bns_section": item.bns_section, "version": item.version,
        "rule": item.rule, "review_status": item.review_status, "author_id": item.author_id,
        "reviewer_id": item.reviewer_id, "source_reference": item.source_reference,
        "effective_from": item.effective_from.isoformat() if item.effective_from else None,
        "created_at": item.created_at.isoformat(),
    } for item in rules]}


@router.post("/rules/{rule_id}/review")
def review_rule(rule_id: str, payload: RuleReviewRequest, request: Request, reviewer: User = Depends(require_roles("reviewer", "admin")), db: Session = Depends(get_db)):
    rule = db.get(StatutoryRuleVersion, rule_id)
    if not rule: raise HTTPException(status_code=404, detail="rule not found")
    if payload.status == "legally_validated" and not reviewer.qualification_reference:
        raise HTTPException(status_code=403, detail="a recorded qualified reviewer reference is required for legal validation")
    rule.review_status = payload.status; rule.reviewer_id = reviewer.id
    decision = ReviewDecision(reviewer_id=reviewer.id, review_type="statutory_rule", target_id=rule.id, status=payload.status, evidence_reference=payload.evidence_reference, notes=payload.notes)
    with transaction(db): db.add(decision); record_audit(db, request_id(request), "rule.review", "statutory_rule", reviewer.id, rule.id, details={"status": payload.status})
    return {"id": rule.id, "review_status": rule.review_status, "reviewer_id": reviewer.id}


@router.post("/rules/{rule_id}/evaluate")
def evaluate_statutory_rule(rule_id: str, facts: dict, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rule = db.get(StatutoryRuleVersion, rule_id)
    if not rule: raise HTTPException(status_code=404, detail="rule not found")
    result = evaluate_rule(rule.rule, facts)
    result["rule_review_status"] = rule.review_status
    result["legal_recommendation_allowed"] = rule.review_status == "legally_validated" and result["value"] == "SUPPORTED_BY_ALLEGATION"
    return result


@router.get("/datasets/statistics")
def dataset_statistics(user: User = Depends(current_user)):
    return json.loads((ROOT / "datasets/processed/dataset_statistics.json").read_text(encoding="utf-8"))


@router.get("/research/results")
def research_results(user: User = Depends(current_user)):
    return {
        "baseline_logistic": json.loads((ROOT / "artifacts/tfidf_logreg/experiment.json").read_text(encoding="utf-8")),
        "baseline_complement_nb": json.loads((ROOT / "artifacts/tfidf_complement_nb/experiment.json").read_text(encoding="utf-8")),
        "hybrid": json.loads((ROOT / "reports/phase2_hybrid_evaluation.json").read_text(encoding="utf-8")),
        "unavailable": ["generic transformer", "InLegalBERT", "validated BNS performance", "multilingual accuracy"],
    }


@router.get("/models")
def model_registry(user: User = Depends(current_user)):
    registry = json.loads((ROOT / "configs/model_registry.json").read_text(encoding="utf-8"))
    for model in registry["models"]:
        for key in ["base_artifact", "calibration_artifact"]:
            if key in model:
                path = ROOT / model[key]; model[f"{key}_bytes"] = path.stat().st_size if path.exists() else None
    return registry


@router.post("/research/counterfactual/compare")
async def counterfactual_compare(payload: CounterfactualCompareRequest, researcher: User = Depends(require_roles("researcher", "admin"))):
    _, _, _, phase2 = phase2_context()
    original, modified = await run_in_threadpool(phase2.backend.predict, [payload.original_text, payload.modified_text], True)
    def summarize(result):
        return {item.label: {"predicted": item.predicted, "raw_probability": item.raw_probability, "calibrated_probability": item.calibrated_probability, "uncertainty_state": item.uncertainty_state} for item in result.predictions}
    left, right = summarize(original), summarize(modified)
    changed = [{"label": label, "original": left[label], "modified": right[label]} for label in left if left[label] != right[label]]
    return {"synthetic": True, "changed_information": payload.changed_information, "changed_predictions": changed, "legal_ground_truth": False, "partition_requirement": "paired examples must remain in the same partition"}


@router.get("/mappings/candidates")
def mapping_candidates(page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200), status_filter: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    with (ROOT / "knowledge/mappings/ipc_bns_mapping.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if status_filter:
        rows = [row for row in rows if row["legal_review_status"] == status_filter]
    latest = {}
    for review in db.scalars(select(ReviewDecision).where(ReviewDecision.review_type == "ipc_bns_mapping").order_by(ReviewDecision.created_at)).all():
        latest[review.target_id] = review
    items = []
    for row in rows[(page - 1) * page_size:page * page_size]:
        target_id = f"IPC:{row['ipc_section']}->BNS:{row['bns_section']}"
        review = latest.get(target_id)
        items.append({
            "ipc_section": row["ipc_section"], "bns_section": row["bns_section"],
            "mapping_relationship": row["mapping_relationship"], "effective_date": row["effective_date"],
            "source_reference": row["source_reference"], "relevant_changes": row["relevant_changes"],
            "review_status": review.status if review else row["legal_review_status"],
            "review_id": review.id if review else None,
        })
    return {"page": page, "page_size": page_size, "total": len(rows), "items": items, "legally_validated_count": sum(item.status == "legally_validated" for item in latest.values())}


@router.post("/mappings/reviews", status_code=201)
def review_mapping(payload: MappingReviewRequestV3, request: Request, reviewer: User = Depends(require_roles("reviewer", "admin")), db: Session = Depends(get_db)):
    if payload.status == "legally_validated" and not reviewer.qualification_reference:
        raise HTTPException(status_code=403, detail="a recorded qualified reviewer reference is required for legal validation")
    with (ROOT / "knowledge/mappings/ipc_bns_mapping.csv").open(encoding="utf-8", newline="") as handle:
        exists = any(row["ipc_section"] == payload.ipc_section and row["bns_section"] == payload.bns_section for row in csv.DictReader(handle))
    if not exists:
        raise HTTPException(status_code=404, detail="official-source correspondence pair not found")
    target_id = f"IPC:{payload.ipc_section}->BNS:{payload.bns_section}"
    review = ReviewDecision(reviewer_id=reviewer.id, review_type="ipc_bns_mapping", target_id=target_id, status=payload.status, evidence_reference=payload.evidence_reference, notes=payload.notes)
    with transaction(db):
        db.add(review); db.flush(); record_audit(db, request_id(request), "mapping.review", "ipc_bns_mapping", reviewer.id, target_id, details={"status": payload.status})
    return {"id": review.id, "target_id": target_id, "status": review.status, "reviewer_id": reviewer.id}


@router.post("/cases/{case_id}/reviews", status_code=201)
def review_case(case_id: str, payload: CaseReviewRequest, request: Request, reviewer: User = Depends(require_roles("reviewer", "admin")), db: Session = Depends(get_db)):
    case = case_for_user(db, case_id, reviewer)
    analysis = db.get(Analysis, payload.analysis_id)
    if not analysis or analysis.case_id != case.id:
        raise HTTPException(status_code=404, detail="analysis not found for case")
    review = ReviewDecision(case_id=case.id, reviewer_id=reviewer.id, review_type="case_assessment", target_id=analysis.id, status=payload.status, evidence_reference=payload.evidence_reference, notes=payload.observations)
    case.status = "closed" if payload.status == "reviewed" else "submitted_for_review"
    with transaction(db):
        db.add(review); db.flush(); record_audit(db, request_id(request), "case.review", "analysis", reviewer.id, analysis.id, details={"status": payload.status})
    return {"id": review.id, "case_id": case.id, "analysis_id": analysis.id, "status": review.status}


@router.get("/reviews")
def review_queue(review_type: str | None = None, status_filter: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200), reviewer: User = Depends(require_roles("reviewer", "admin")), db: Session = Depends(get_db)):
    query = select(ReviewDecision)
    if review_type: query = query.where(ReviewDecision.review_type == review_type)
    if status_filter: query = query.where(ReviewDecision.status == status_filter)
    rows = db.scalars(query.order_by(ReviewDecision.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"page": page, "page_size": page_size, "items": [{
        "id": item.id, "case_id": item.case_id, "reviewer_id": item.reviewer_id,
        "review_type": item.review_type, "target_id": item.target_id, "status": item.status,
        "evidence_reference": item.evidence_reference, "notes": item.notes,
        "created_at": item.created_at.isoformat(),
    } for item in rows]}


def read_benchmark_candidates() -> list[dict]:
    path = ROOT / "datasets/benchmark/lawguard_bench_candidates.jsonl"
    if not path.exists():
        return []
    records = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip(): records.append(json.loads(line))
    return records


@router.get("/benchmark")
def benchmark_queue(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), category: str | None = None, user: User = Depends(require_roles("reviewer", "researcher", "admin")), db: Session = Depends(get_db)):
    records = read_benchmark_candidates()
    annotations = {item.record_id: item for item in db.scalars(select(BenchmarkAnnotationRecord).order_by(BenchmarkAnnotationRecord.created_at)).all()}
    def inferred_category(item):
        return "multi_label" if len(item.get("original_ipc_labels", [])) > 1 else ("multilingual" if item.get("language") not in {"en", "en-likely"} else "standard")
    if category: records = [item for item in records if inferred_category(item) == category]
    page_records = []
    for item in records[(page - 1) * page_size:page * page_size]:
        annotation = annotations.get(item["record_id"])
        page_records.append({
            "record_id": item["record_id"], "language": item.get("language"), "source_type": item.get("source_type"),
            "category": annotation.category if annotation else inferred_category(item),
            "annotation_status": annotation.status if annotation else "unannotated",
            "original_ipc_labels": item.get("original_ipc_labels", []), "candidate_bns_labels": item.get("candidate_bns_labels", []),
            "dataset_version": item.get("dataset_version"),
        })
    status_counts = {"unannotated": len(records) - len([key for key in annotations if any(r["record_id"] == key for r in records)])}
    for annotation in annotations.values(): status_counts[annotation.status] = status_counts.get(annotation.status, 0) + 1
    return {"page": page, "page_size": page_size, "total": len(records), "items": page_records, "status_counts": status_counts, "validated_ground_truth": sum(item.status == "qualified_approved" for item in annotations.values())}


@router.get("/benchmark/{record_id}")
def benchmark_candidate_detail(record_id: str, reviewer: User = Depends(require_roles("reviewer", "admin")), db: Session = Depends(get_db)):
    item = next((row for row in read_benchmark_candidates() if row["record_id"] == record_id), None)
    if not item: raise HTTPException(status_code=404, detail="benchmark candidate not found")
    redacted, findings = PrivacyRedactor().redact(item.get("narrative", ""))
    history = db.scalars(select(BenchmarkAnnotationRecord).where(BenchmarkAnnotationRecord.record_id == record_id).order_by(BenchmarkAnnotationRecord.created_at.desc())).all()
    return {
        "record_id": record_id, "narrative": redacted, "privacy_finding_count": len(findings),
        "language": item.get("language"), "source_type": item.get("source_type"),
        "original_ipc_labels": item.get("original_ipc_labels", []), "candidate_bns_labels": item.get("candidate_bns_labels", []),
        "source_references": item.get("source_references", []), "dataset_version": item.get("dataset_version"),
        "history": [{"id": row.id, "status": row.status, "category": row.category, "reviewer_id": row.reviewer_id, "annotation": row.annotation, "created_at": row.created_at.isoformat()} for row in history],
        "ground_truth_warning": "candidate selection is not qualified legal ground truth",
    }


@router.post("/benchmark/reviews", status_code=201)
def review_benchmark(payload: BenchmarkReviewRequest, request: Request, reviewer: User = Depends(require_roles("reviewer", "admin")), db: Session = Depends(get_db)):
    if payload.status == "qualified_approved" and not reviewer.qualification_reference:
        raise HTTPException(status_code=403, detail="a recorded qualified reviewer reference is required for benchmark approval")
    if payload.record_id not in {item["record_id"] for item in read_benchmark_candidates()}:
        raise HTTPException(status_code=404, detail="benchmark candidate not found")
    record = BenchmarkAnnotationRecord(record_id=payload.record_id, dataset_version="LawGuard-Bench-candidates-v0.1.0", category=payload.category, source_type="source", annotation=payload.annotation, status=payload.status, reviewer_id=reviewer.id)
    decision = ReviewDecision(reviewer_id=reviewer.id, review_type="benchmark_annotation", target_id=payload.record_id, status=payload.status, evidence_reference=payload.evidence_reference, payload=payload.annotation)
    with transaction(db):
        db.add_all([record, decision]); db.flush(); record_audit(db, request_id(request), "benchmark.review", "benchmark_candidate", reviewer.id, payload.record_id, details={"status": payload.status})
    return {"id": record.id, "record_id": record.record_id, "status": record.status, "reviewer_id": reviewer.id}


@router.get("/audit")
def audit_events(page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200), action: str | None = None, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    query = select(AuditEvent)
    if action: query = query.where(AuditEvent.action == action)
    items = db.scalars(query.order_by(AuditEvent.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"page": page, "page_size": page_size, "items": [{"id": item.id, "actor_id": item.actor_id, "request_id": item.request_id, "action": item.action, "resource_type": item.resource_type, "resource_id": item.resource_id, "outcome": item.outcome, "details": item.details, "created_at": item.created_at.isoformat()} for item in items]}


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    case_query = select(func.count(Case.id))
    if user.role not in {"admin", "reviewer"}: case_query = case_query.where(Case.owner_id == user.id)
    return {
        "authorized_case_count": db.scalar(case_query),
        "pending_reviews": db.scalar(select(func.count(ReviewDecision.id)).where(ReviewDecision.status.in_(["in_review", "needs_revision"]))) or 0,
        "active_clarifications": db.scalar(select(func.count(ClarificationSession.id)).where(ClarificationSession.status == "active")) or 0,
        "abstention_count": db.scalar(select(func.count(Analysis.id)).where(Analysis.decision == "ABSTAIN")) or 0,
        "model_version": "tfidf_logreg_phase1+platt_conformal_v1",
        "knowledge_version": "lawguard-kb-2026.12.03",
        "system_health": "operational",
    }


@router.get("/health")
def health():
    model_loaded = False
    try:
        phase2_context()
        model_loaded = True
    except Exception:
        model_loaded = False
    process = psutil.Process()
    return {
        "status": "ok", "api_version": "3.0.0", "database": "reachable",
        "memory_rss_bytes": process.memory_info().rss, "cpu_percent": process.cpu_percent(interval=None),
        "model_loaded": model_loaded,
    }
