import pytest

from app.ai_dataset_split import DatasetSplit
from app.ai_ml_training import train_logistic_baseline
from app.ai_research_report import build_ai_research_evaluation_report
from app.ai_training_manifest import create_training_run_manifest

from test_ai_ml_training import fixture


def manifest_for(split):
    return create_training_run_manifest(
        dataset_id="offline-fixture",
        dataset_version="ml-fixture-v1",
        feature_contract_version="1.0",
        algorithm_id="logistic-baseline-v1",
        random_seed=17,
        split=split,
        configuration={"learning_rate": 0.05, "iterations": 1200},
    )


def test_unified_report_contains_paired_metrics_and_no_raw_records():
    split = fixture()
    model = train_logistic_baseline(split)
    report = build_ai_research_evaluation_report(
        model=model, split=split, manifest=manifest_for(split), review_threshold=0.5
    )
    payload = report.to_dict()
    assert payload["dataset_id"] == "offline-fixture"
    assert payload["holdout_comparison"]["holdout_is_independent"] is True
    assert payload["holdout_comparison"]["logistic"]["sample_count"] == 2
    assert payload["holdout_comparison"]["weighted_rule"]["sample_count"] == 2
    assert payload["validation_logistic"]["sample_count"] == 2
    assert payload["operationally_validated"] is False
    assert payload["evaluation_scope"] == "authorized_metadata_research_only"
    assert "h1" not in str(payload)
    assert "features" not in payload


def test_unified_report_rejects_manifest_partition_count_mismatch():
    split = fixture()
    model = train_logistic_baseline(split)
    original = manifest_for(split)
    wrong = original.__class__(
        **{**original.__dict__, "holdout_sample_count": original.holdout_sample_count + 1}
    )
    with pytest.raises(ValueError, match="partition counts"):
        build_ai_research_evaluation_report(model=model, split=split, manifest=wrong)


def test_unified_report_rejects_invalid_threshold():
    split = fixture()
    model = train_logistic_baseline(split)
    with pytest.raises(ValueError, match="review_threshold"):
        build_ai_research_evaluation_report(
            model=model, split=split, manifest=manifest_for(split), review_threshold=float("nan")
        )
