from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_synthetic_change_recommends_review() -> None:
    response = client.post(
        "/api/v1/analysis/preview",
        json={
            "scenario": "arp_identity_change",
            "asset_id": "lab-router-01",
            "observed_change": True,
            "trusted_baseline_available": True,
            "source_is_authorized": True,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "review_recommended"
    assert data["risk_level"] == "moderate"
    assert data["confidence"] == 0.5


def test_missing_baseline_withholds_conclusion() -> None:
    response = client.post(
        "/api/v1/analysis/preview",
        json={
            "scenario": "dns_resolver_change",
            "asset_id": "lab-host-02",
            "observed_change": True,
            "trusted_baseline_available": False,
            "source_is_authorized": True,
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_data"


def test_unknown_fields_are_rejected() -> None:
    response = client.post(
        "/api/v1/analysis/preview",
        json={
            "scenario": "arp_identity_change",
            "asset_id": "lab-router-01",
            "observed_change": True,
            "unexpected": "must-not-be-accepted",
        },
    )
    assert response.status_code == 422
