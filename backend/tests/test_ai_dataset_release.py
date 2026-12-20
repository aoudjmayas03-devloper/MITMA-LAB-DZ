import pytest

from app.ai_dataset_contract import GovernedDatasetRecord
from app.ai_dataset_quality import audit_governed_dataset
from app.ai_dataset_split import split_governed_dataset
from app.ai_dataset_release import assess_model_release
from app.ai_evaluation import evaluate_synthetic_dataset


def record(sample_id, label, environment):
    return GovernedDatasetRecord.model_validate({
        "schema_version": "1.0",
        "sample_id": sample_id,
        "dataset_version": "field-v1",
        "scenario": "arp_identity_change",
        "label": label,
        "label_evidence_ref": f"evidence-{sample_id}",
        "authorization_record_ref": "authorization-record-1",
        "environment_ref": environment,
        "time_window_ref": f"window-{sample_id}",
        "independently_reviewed": True,
        "features": {
            "deviation_score": 0.2,
            "corroborating_signal_count": 1,
            "repeated_observations": 2,
            "baseline_sample_count": 25,
        },
    })


def approved_fixture():
    rows = [
        record("a", "confirmed_benign", "env-a"),
        record("b", "confirmed_incident", "env-b"),
        record("c", "confirmed_benign", "env-c"),
        record("d", "confirmed_incident", "env-d"),
        record("e", "confirmed_benign", "env-e"),
        record("f", "confirmed_incident", "env-f"),
    ]
    split = split_governed_dataset(rows)
    quality = audit_governed_dataset(rows)
    # Build a count-consistent evaluation object using the existing evaluator.
    from app.ai_synthetic_dataset import build_synthetic_dataset
    evaluation = evaluate_synthetic_dataset(
        build_synthetic_dataset(benign_count=50, anomalous_count=50),
        review_threshold=0.35,
    )
    evaluation = evaluation.__class__(
        sample_count=len(split.holdout),
        true_positive=1,
        false_positive=0,
        true_negative=1,
        false_negative=max(0, len(split.holdout) - 2),
        accuracy=1.0 / len(split.holdout),
        precision=1.0,
        recall=1.0 / (1 + max(0, len(split.holdout) - 2)),
        specificity=1.0,
        f1=0.5,
    )
    return quality, split, evaluation


def test_release_gate_accepts_complete_evidence_only():
    quality, split, evaluation = approved_fixture()
    result = assess_model_release(
        dataset_id="authorized-field-study-v1",
        dataset_is_synthetic=False,
        authorization_verified=True,
        quality_report=quality,
        split=split,
        holdout_evaluation=evaluation,
        independent_approval_ref="review-approval-42",
        artifact_sha256="a" * 64,
    )
    assert result.eligible
    assert result.blockers == ()


def test_release_gate_fails_closed_for_synthetic_or_incomplete_evidence():
    quality, split, evaluation = approved_fixture()
    result = assess_model_release(
        dataset_id="synthetic-fixture",
        dataset_is_synthetic=True,
        authorization_verified=False,
        quality_report=quality,
        split=split,
        holdout_evaluation=evaluation,
        independent_approval_ref=None,
        artifact_sha256="not-a-digest",
    )
    assert not result.eligible
    assert len(result.blockers) == 4


def test_release_gate_rejects_quality_warnings_and_holdout_mismatch():
    quality, split, evaluation = approved_fixture()
    bad_quality = quality.__class__(
        sample_count=quality.sample_count,
        label_counts=quality.label_counts,
        scenario_counts=quality.scenario_counts,
        unreviewed_count=1,
        uncertain_count=0,
        conflicting_evidence_refs=(),
        class_imbalance_ratio=1.0,
        warnings=("unreviewed labels",),
    )
    bad_evaluation = evaluation.__class__(
        sample_count=evaluation.sample_count + 1,
        true_positive=evaluation.true_positive,
        false_positive=evaluation.false_positive,
        true_negative=evaluation.true_negative,
        false_negative=evaluation.false_negative,
        accuracy=evaluation.accuracy,
        precision=evaluation.precision,
        recall=evaluation.recall,
        specificity=evaluation.specificity,
        f1=evaluation.f1,
    )
    result = assess_model_release(
        dataset_id="field-study-v1",
        dataset_is_synthetic=False,
        authorization_verified=True,
        quality_report=bad_quality,
        split=split,
        holdout_evaluation=bad_evaluation,
        independent_approval_ref="review-42",
        artifact_sha256="b" * 64,
    )
    assert not result.eligible
    assert any("quality audit" in item for item in result.blockers)
    assert any("count does not match" in item for item in result.blockers)
