"""Unified, offline research report for paired defensive model evaluation.

This report combines a frozen logistic baseline's validation/holdout metrics
with a paired holdout comparison against the transparent weighted rule.
It contains aggregate metrics and fingerprints only, never raw records.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math

from .ai_dataset_split import DatasetSplit
from .ai_ml_training import (
    BaselineComparison,
    ClassificationMetrics,
    LogisticModel,
    compare_baselines_on_holdout,
    evaluate_validation_and_holdout,
)
from .ai_training_manifest import TrainingRunManifest


@dataclass(frozen=True)
class AIResearchEvaluationReport:
    """Deterministic aggregate report; not evidence of field performance."""

    dataset_id: str
    dataset_version: str
    algorithm_id: str
    run_fingerprint: str
    split_fingerprint: str
    configuration_fingerprint: str
    train_sample_count: int
    validation_sample_count: int
    holdout_sample_count: int
    review_threshold: float
    validation_logistic: ClassificationMetrics
    holdout_logistic: ClassificationMetrics
    holdout_comparison: BaselineComparison
    evaluation_scope: str = "authorized_metadata_research_only"
    operationally_validated: bool = False

    def to_dict(self) -> dict:
        """Return stable JSON-compatible data with explicit research limits."""
        return {
            "algorithm_id": self.algorithm_id,
            "configuration_fingerprint": self.configuration_fingerprint,
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "evaluation_scope": self.evaluation_scope,
            "holdout_comparison": {
                "holdout_is_independent": self.holdout_comparison.holdout_is_independent,
                "logistic": asdict(self.holdout_comparison.logistic),
                "review_threshold": self.holdout_comparison.review_threshold,
                "weighted_rule": asdict(self.holdout_comparison.weighted_rule),
            },
            "holdout_logistic": asdict(self.holdout_logistic),
            "holdout_sample_count": self.holdout_sample_count,
            "operationally_validated": self.operationally_validated,
            "review_threshold": self.review_threshold,
            "run_fingerprint": self.run_fingerprint,
            "split_fingerprint": self.split_fingerprint,
            "train_sample_count": self.train_sample_count,
            "validation_logistic": asdict(self.validation_logistic),
            "validation_sample_count": self.validation_sample_count,
            "limitations": [
                "research_metrics_only",
                "not_real_world_detection_accuracy",
                "not_an_attack_probability",
                "requires_independent_dataset_and_security_review",
            ],
        }


def build_ai_research_evaluation_report(
    *,
    model: LogisticModel,
    split: DatasetSplit,
    manifest: TrainingRunManifest,
    review_threshold: float = 0.5,
) -> AIResearchEvaluationReport:
    """Build a paired, privacy-minimized report from one frozen training run."""
    if not isinstance(manifest, TrainingRunManifest):
        raise ValueError("a validated training-run manifest is required")
    if not math.isfinite(review_threshold) or not 0.0 <= review_threshold <= 1.0:
        raise ValueError("review_threshold must be finite and between 0 and 1")

    actual_counts = (
        len(split.train),
        len(split.validation),
        len(split.holdout),
    )
    declared_counts = (
        manifest.train_sample_count,
        manifest.validation_sample_count,
        manifest.holdout_sample_count,
    )
    if actual_counts != declared_counts:
        raise ValueError("manifest partition counts do not match the supplied split")

    validation_metrics, holdout_metrics = evaluate_validation_and_holdout(
        model, split, review_threshold=review_threshold
    )
    paired = compare_baselines_on_holdout(
        model, split, review_threshold=review_threshold
    )
    return AIResearchEvaluationReport(
        dataset_id=manifest.dataset_id,
        dataset_version=manifest.dataset_version,
        algorithm_id=manifest.algorithm_id,
        run_fingerprint=manifest.run_fingerprint,
        split_fingerprint=manifest.split_fingerprint,
        configuration_fingerprint=manifest.configuration_fingerprint,
        train_sample_count=actual_counts[0],
        validation_sample_count=actual_counts[1],
        holdout_sample_count=actual_counts[2],
        review_threshold=review_threshold,
        validation_logistic=validation_metrics,
        holdout_logistic=holdout_metrics,
        holdout_comparison=paired,
    )


__all__ = ["AIResearchEvaluationReport", "build_ai_research_evaluation_report"]
