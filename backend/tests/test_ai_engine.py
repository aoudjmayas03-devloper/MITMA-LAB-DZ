import pytest
from pydantic import ValidationError

from app.ai_engine import SyntheticTelemetryWindow, analyze_synthetic_window


def make_event(**overrides):
    values = {
        "scenario": "arp_identity_change",
        "asset_id": "synthetic-router-01",
        "source_is_authorized": True,
        "trusted_baseline_available": True,
        "baseline_sample_count": 100,
        "deviation_score": 0.9,
        "corroborating_signal_count": 4,
        "repeated_observations": 5,
    }
    values.update(overrides)
    return SyntheticTelemetryWindow(**values)


def test_high_synthetic_score_is_explained_and_prioritized():
    result = analyze_synthetic_window(make_event())

    assert result.engine == "explainable-anomaly-scorer"
    assert result.model_version == "0.1.0"
    assert result.status == "high_priority_review"
    assert result.risk_level == "high"
    assert result.anomaly_score == 0.95
    assert 0.0 <= result.confidence <= 1.0
    assert any("threshold" in reason for reason in result.reasons)
    assert any("not a trained ML model" in item for item in result.limitations)


def test_low_score_is_not_misrepresented_as_proof_of_safety():
    result = analyze_synthetic_window(
        make_event(
            deviation_score=0.0,
            corroborating_signal_count=0,
            repeated_observations=0,
        )
    )

    assert result.status == "baseline_consistent"
    assert result.risk_level == "low"
    assert any("not proof" in item for item in result.limitations)


def test_unauthorized_source_withholds_analysis():
    result = analyze_synthetic_window(make_event(source_is_authorized=False))

    assert result.status == "insufficient_data"
    assert result.anomaly_score == 0.0
    assert result.confidence == 0.0
    assert result.risk_level == "undetermined"


@pytest.mark.parametrize(
    "overrides",
    [
        {"trusted_baseline_available": False},
        {"baseline_sample_count": 19},
    ],
)
def test_missing_or_weak_baseline_withholds_conclusion(overrides):
    result = analyze_synthetic_window(make_event(**overrides))

    assert result.status == "insufficient_data"
    assert result.risk_level == "undetermined"


@pytest.mark.parametrize(
    "field,value",
    [
        ("deviation_score", 1.1),
        ("deviation_score", -0.1),
        ("corroborating_signal_count", 21),
        ("repeated_observations", 101),
        ("unexpected_field", "not-allowed"),
    ],
)
def test_invalid_or_unexpected_features_are_rejected(field, value):
    with pytest.raises(ValidationError):
        make_event(**{field: value})
