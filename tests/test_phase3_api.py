from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from services.api.app import app
from services.api.database import Base, get_db


def client_with_database():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, expire_on_commit=False)
    def override():
        with maker() as session:
            yield session
    app.dependency_overrides[get_db] = override
    return TestClient(app), engine


def bootstrap(client):
    response = client.post("/api/v3/auth/bootstrap", json={"email": "root@example.test", "display_name": "Test administrator", "password": "A-secure-test-password-2026!"})
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_phase3_auth_case_inference_and_access_isolation():
    client, engine = client_with_database()
    with client:
        admin = bootstrap(client)
        user = client.post("/api/v3/admin/users", headers=admin, json={"email": "analyst@example.test", "display_name": "Test analyst", "password": "Another-secure-password-2026!", "role": "analyst"})
        assert user.status_code == 201
        analyst_token = client.post("/api/v3/auth/login", json={"email": "analyst@example.test", "password": "Another-secure-password-2026!"}).json()["access_token"]
        analyst = {"Authorization": f"Bearer {analyst_token}"}
        case = client.post("/api/v3/cases", headers=admin, json={"title": "Synthetic access-control fixture", "narrative": "On 15 June 2024, a person allegedly threatened another person at Mumbai and caused an injury."})
        assert case.status_code == 201
        assert client.get(f"/api/v3/cases/{case.json()['id']}", headers=analyst).status_code == 403
        analysis = client.post(f"/api/v3/cases/{case.json()['id']}/analyze", headers=admin)
        assert analysis.status_code == 201
        body = analysis.json()
        assert body["model"]["target_legal_code"] == "IPC"
        assert body["legally_reviewed_bns_recommendations"] == []
        assert body["uncertainty_decision"]["decision"] in {"REQUEST_CLARIFICATION", "QUALIFIED_REVIEW_REQUIRED", "ABSTAIN"}
        explanation = client.post(f"/api/v3/cases/{case.json()['id']}/explanation", headers=admin)
        assert explanation.status_code == 200 and explanation.json()["external_transmission"] is False
        uploaded = client.post(
            f"/api/v3/cases/{case.json()['id']}/documents", headers=admin,
            files={"file": ("synthetic.txt", b"This is an explicitly synthetic supporting document for secure parser testing.", "text/plain")},
        )
        assert uploaded.status_code == 201
        documents = client.get(f"/api/v3/cases/{case.json()['id']}/documents", headers=admin)
        assert documents.status_code == 200 and documents.json()["items"][0]["filename"] == "synthetic.txt"
        case_review = client.post(f"/api/v3/cases/{case.json()['id']}/reviews", headers=admin, json={
            "analysis_id": body["analysis_id"], "status": "needs_information",
            "observations": "Synthetic review fixture requires a date clarification.", "evidence_reference": "local-test:evidence",
        })
        assert case_review.status_code == 201
        assert client.get("/api/v3/reviews", headers=admin).json()["items"][0]["status"] == "needs_information"
        source = "https://official.example.test/statute"
        rule = client.post("/api/v3/rules", headers=admin, json={
            "bns_section": "1", "source_reference": source,
            "rule": {"operator": "FACT", "fact_key": "alleged_action", "source_reference": source},
        })
        assert rule.status_code == 201
        assert client.get("/api/v3/rules", headers=admin).json()["items"][0]["review_status"] == "draft"
        rule_approval = client.post(f"/api/v3/rules/{rule.json()['id']}/review", headers=admin, json={
            "status": "legally_validated", "evidence_reference": "local-test:evidence", "notes": "synthetic test",
        })
        assert rule_approval.status_code == 403
    app.dependency_overrides.clear(); engine.dispose()


def test_phase3_rejects_unqualified_legal_approval_and_exposes_integrity():
    client, engine = client_with_database()
    with client:
        headers = bootstrap(client)
        review = client.post("/api/v3/mappings/reviews", headers=headers, json={"ipc_section": "302", "bns_section": "103", "status": "legally_validated", "evidence_reference": "official-source:test", "notes": "synthetic test"})
        assert review.status_code == 403
        integrity = client.get("/api/v3/knowledge/integrity", headers=headers)
        assert integrity.status_code == 200
        assert integrity.json()["legally_validated_edges"] == 0
        assert client.get("/api/v3/benchmark", headers=headers).status_code == 200
    app.dependency_overrides.clear(); engine.dispose()


def test_phase3_health_and_structured_errors():
    client, engine = client_with_database()
    with client:
        assert client.get("/api/v3/health").status_code == 200
        failure = client.get("/api/v3/cases/not-found")
        assert failure.status_code == 401
        assert failure.json()["error"]["code"] == "UNAUTHENTICATED"
        assert failure.headers["x-request-id"]
    app.dependency_overrides.clear(); engine.dispose()


def test_guest_sessions_are_isolated_and_cannot_administer():
    client, engine = client_with_database()
    with client:
        first = client.post("/api/v3/auth/guest")
        second = client.post("/api/v3/auth/guest")
        assert first.status_code == second.status_code == 201
        a = {"Authorization": f"Bearer {first.json()['access_token']}"}
        b = {"Authorization": f"Bearer {second.json()['access_token']}"}
        case = client.post("/api/v3/cases", headers=a, json={"title":"Synthetic guest fixture", "narrative":"A synthetic person allegedly threatened another person during a dispute."})
        assert case.status_code == 201
        assert client.get(f"/api/v3/cases/{case.json()['id']}", headers=b).status_code == 403
        assert client.get("/api/v3/admin/users", headers=a).status_code == 403
    app.dependency_overrides.clear(); engine.dispose()


def test_complete_statutory_snapshot_api_is_grounded_and_separate_from_model():
    import pytest
    from services.intelligence.statutes import StatutoryCorpus
    if not StatutoryCorpus().records:
        pytest.skip('Local-only official corpus is not present in source-only CI')
    client, engine = client_with_database()
    with client:
        token = client.post('/api/v3/auth/guest').json()['access_token']
        headers = {'Authorization': 'Bearer '+token}
        assert client.get('/api/v3/statutes/status').status_code == 401
        status = client.get('/api/v3/statutes/status', headers=headers).json()
        assert status['coverage']['BNS']['extracted_sections'] == 358
        provision = client.get('/api/v3/statutes/BNS/106?event_date=2026-01-01', headers=headers)
        assert provision.status_code == 200
        assert 'UNRESOLVED' in provision.json()['temporal']['status']
        assert provision.json()['qualified_approval'] is False
        older = client.get('/api/v3/statutes/IPC/378?version=older', headers=headers)
        assert older.status_code == 200 and 'uppolice.gov.in' in older.json()['source_reference']
        assert client.get('/api/v3/retrieval/search?q=theft&event_date=2024-99-99', headers=headers).status_code == 422
        retrieved = client.get('/api/v3/retrieval/search?q=BNS%20358&code=BNS', headers=headers).json()['items']
        assert retrieved[0]['section'] == '358' and retrieved[0]['citation_verified']
        case = client.post('/api/v3/cases', headers=headers, json={'title':'SYNTHETIC statute integration fixture','narrative':'A synthetic person allegedly threatened another person with harm. The event date is unknown.'}).json()
        result = client.post(f"/api/v3/cases/{case['id']}/analyze", headers=headers).json()
        assert result['model']['target_legal_code'] == 'IPC'
        suggestions = result['independent_statutory_suggestions']
        assert {s['code'] for s in suggestions} == {'IPC','BNS'}
        assert all(s['citation_verified'] and not s['reading_assistance']['qualified_approval'] for s in suggestions)
        assert result['legally_reviewed_bns_recommendations'] == []
    app.dependency_overrides.clear(); engine.dispose()
