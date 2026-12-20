"""MITMA LAB DZ API entry point."""
from dataclasses import asdict

from fastapi import FastAPI

from .ai_engine import AIAnalysisResult, SyntheticTelemetryWindow, analyze_synthetic_window
from .ai_evaluation import evaluate_synthetic_dataset
from .ai_synthetic_dataset import build_synthetic_dataset
from .detection import analyze_synthetic_indicator
from .schemas import Finding, SyntheticEvaluationReport, SyntheticIndicator

app = FastAPI(
    title="MITMA LAB DZ",
    description=(
        "Defensive network-security research API. "
        "Analysis endpoints accept synthetic indicators only."
    ),
    version="0.2.0",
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
    report = asdict(
        evaluate_synthetic_dataset(
            build_synthetic_dataset(benign_count=50, anomalous_count=50),
            review_threshold=0.35,
        )
    )
    return SyntheticEvaluationReport(
        dataset="synthetic_only",
        review_threshold=0.35,
        **report,
    )
