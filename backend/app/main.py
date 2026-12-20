"""MITMA LAB DZ API entry point."""
from fastapi import FastAPI

from .ai_engine import AIAnalysisResult, SyntheticTelemetryWindow, analyze_synthetic_window
from .detection import analyze_synthetic_indicator
from .schemas import Finding, SyntheticIndicator

app = FastAPI(
    title="MITMA LAB DZ",
    description=(
        "Defensive network-security research API. "
        "Analysis endpoints accept synthetic indicators only."
    ),
    version="0.1.0",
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
