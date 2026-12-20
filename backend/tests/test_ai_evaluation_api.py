from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_synthetic_evaluation_endpoint_returns_bounded_metrics():
    response = client.get("/api/v1/ai/evaluation-synthetic")

    assert response.status_code == 200
    data = response.json()
    assert data["dataset"] == "synthetic_only"
    assert data["review_threshold"] == 0.35
    assert data["sample_count"] == 100
    assert (
        data["true_positive"]
        + data["false_positive"]
        + data["true_negative"]
        + data["false_negative"]
    ) == 100
    for metric in ("accuracy", "precision", "recall", "specificity", "f1_score"):
        assert 0.0 <= data[metric] <= 1.0


def test_synthetic_evaluation_endpoint_is_reproducible():
    first = client.get("/api/v1/ai/evaluation-synthetic").json()
    second = client.get("/api/v1/ai/evaluation-synthetic").json()

    assert first == second


def test_evaluation_endpoint_publishes_strict_response_schema():
    schema = app.openapi()
    response_schema = schema["paths"]["/api/v1/ai/evaluation-synthetic"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]

    assert response_schema["$ref"] == "#/components/schemas/SyntheticEvaluationReport"
    model_schema = schema["components"]["schemas"]["SyntheticEvaluationReport"]
    assert model_schema["additionalProperties"] is False
    assert set(model_schema["required"]) == {
        "dataset", "review_threshold", "sample_count", "true_positive",
        "false_positive", "true_negative", "false_negative", "accuracy",
        "precision", "recall", "specificity", "f1_score",
    }
