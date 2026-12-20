"""MITMA LAB DZ API entry point."""
from dataclasses import asdict

from fastapi import FastAPI

from .ai_engine import AIAnalysisResult, SyntheticTelemetryWindow, analyze_synthetic_window
from .ai_evaluation import (\n    evaluate_synthetic_dataset,\n    evaluate_synthetic_dataset_by_scenario,\n    evaluate_threshold_sweep,\n)
from .ai_synthetic_dataset import build_synthetic_dataset
from .detection import analyze_synthetic_indicator
from .schemas import (\n    Finding,\n    ScenarioEvaluationReport,\n    SyntheticEvaluationReport,\n    SyntheticIndicator,\n    ThresholdEvaluationReport,\n)

app = FastAPI(
    title="MITMA LAB DZ",
    description=(
        "Defensive network-security research API. "
        "Analysis endpoints accept synthetic indicators only."
    ),
    version="0.3.0",
)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "mitma-lab-dz"}


@app.post(
    "/api/v1/analysis/preview",
    response_model=Finding,
    tags=["defensive-analysis"],
)
def preview_analysis(event: SyntheticIndicator) -> Finding:
    """Analyze a synthetic indicator with transparent demonstration rules."""
    return analyze_synthetic_indicator(event)


@app.post(
    "/api/v1/ai/analyze-synthetic",
    response_model=AIAnalysisResult,
    tags=["experimental-ai"],
)
def analyze_synthetic_telemetry(event: SyntheticTelemetryWindow) -> AIAnalysisResult:
    """Return an explainable score for a synthetic feature window only."""
    return analyze_synthetic_window(event)


@app.get(
    "/api/v1/ai/evaluation-synthetic",
    response_model=SyntheticEvaluationReport,
    tags=["experimental-ai"],
)
def synthetic_evaluation_report() -> SyntheticEvaluationReport:
    """Return reproducible evaluation metrics for built-in synthetic fixtures."""
    samples = build_synthetic_dataset(benign_count=50, anomalous_count=50)
    report = asdict(
        evaluate_synthetic_dataset(samples, review_threshold=0.35)
    )
    by_scenario = [
        ScenarioEvaluationReport(scenario=scenario, **asdict(metrics))
        for scenario, metrics in evaluate_synthetic_dataset_by_scenario(
            samples, review_threshold=0.35
        ).items()
    ]
    threshold_sweep = [
        ThresholdEvaluationReport(threshold=threshold, **asdict(metrics))
        for threshold, metrics in evaluate_threshold_sweep(samples).items()
    ]
    return SyntheticEvaluationReport(
        dataset="synthetic_only",
        review_threshold=0.35,
        by_scenario=by_scenario,
        threshold_sweep=threshold_sweep,
        **report,
    )
