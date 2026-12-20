# AI Detection Engine — Prototype v0.1

## Current implementation

The repository now contains an explainable anomaly-scoring prototype at
`backend/app/ai_engine.py`. It accepts only a bounded synthetic telemetry
summary and returns:

- an anomaly score from 0.0 to 1.0;
- an evidence-quality confidence value, explicitly **not** an attack probability;
- a review-priority status;
- human-readable reasons and limitations.

This is an initial research baseline using deterministic weighted scoring. It is
not yet a trained machine-learning model and must not be presented as one.

## Feature scoring

The prototype calculates:

| Feature | Normalization | Weight |
|---|---:|---:|
| Baseline deviation | supplied value in [0, 1] | 0.50 |
| Corroborating signals | min(count / 4, 1) | 0.25 |
| Repeated observations | min(count / 5, 1) | 0.15 |
| Baseline quality | min(reference samples / 100, 1) | 0.10 |

The weighted sum is clamped to [0, 1]. Thresholds are initial engineering
defaults, not empirically validated thresholds:

- below 0.35: baseline-consistent;
- 0.35 to below 0.65: analyst review recommended;
- 0.65 and above: high-priority analyst review.

A score is not a probability and does not establish that an attack occurred.

## Fail-closed conditions

The engine withholds a conclusion when the source is not authorized, a trusted
baseline is unavailable, or fewer than 20 baseline reference samples are
provided. Input schemas reject unknown fields and bound all numeric features.

## Privacy and safety boundary

- Synthetic feature summaries only.
- No packet capture, payload inspection, credential collection, or live network
  discovery.
- No automatic blocking, disconnection, or other disruptive countermeasure.
- No training on personal data or production network data in this prototype.

## Validation and next research stages

The unit tests cover scoring, explanations, invalid feature ranges, weak
baselines, and unauthorized sources. Before any real-world use, the project
needs a documented dataset, representative benign and anomalous samples,
train/validation/test separation, calibration, false-positive analysis,
drift monitoring, and independent security review. A later learned model must
be compared against this transparent baseline and must preserve analyst
oversight.
