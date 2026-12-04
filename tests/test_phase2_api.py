from fastapi.testclient import TestClient

from services.api.app import app


def test_api_keeps_ipc_candidates_and_reviewed_recommendations_separate():
    with TestClient(app) as client:
        response = client.post("/v1/analyze", json={
            "narrative": "The complainant states that several people assaulted and threatened him at his residence."
        })
    assert response.status_code == 200
    payload = response.json()
    assert payload["model"]["target_legal_code"] == "IPC"
    assert isinstance(payload["ipc_model_predictions"], list)
    assert all(item["legal_effect"].startswith("candidate") for item in payload["candidate_bns_mappings"])
    assert payload["legally_reviewed_bns_recommendations"] == []
    assert payload["supervision"]["mapping_candidates_are_legal_ground_truth"] is False


def test_api_rejects_unregistered_legal_reviewer():
    with TestClient(app) as client:
        response = client.post("/v1/reviews/mappings", json={
            "ipc_section": "302", "bns_section": "103", "status": "legally_validated",
            "reviewer_id": "not-registered", "evidence_reference": "https://www.ncrb.mha.gov.in/example", "notes": ""
        })
    assert response.status_code == 403


def test_api_rejects_nonexistent_official_mapping_pair_before_review():
    with TestClient(app) as client:
        response = client.post("/v1/reviews/mappings", json={
            "ipc_section": "999", "bns_section": "999", "status": "in_review",
            "reviewer_id": "not-registered", "evidence_reference": "https://www.ncrb.mha.gov.in/example", "notes": ""
        })
    assert response.status_code == 400
    assert "not present" in response.json()["detail"]


def test_api_requires_authorized_fact_verifier():
    with TestClient(app) as client:
        response = client.post("/v1/analyze", json={
            "narrative": "The complainant reports a fictional event for supervised analysis only.",
            "verified_facts": {"example_fact": True},
            "fact_verifier_id": "not-registered"
        })
    assert response.status_code == 403


def test_security_headers_and_local_ui_are_served():
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "LawGuard" in response.text
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_official_mapping_review_queue_is_paginated_and_unreviewed():
    with TestClient(app) as client:
        response = client.get("/v1/mappings/candidates?offset=0&limit=5")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 505
    assert len(payload["records"]) == 5
    assert all(item["official_status"] == "unreviewed" for item in payload["records"])

