"""Prometheus metrics definitions."""

from prometheus_client import Counter, Gauge, Histogram

REQUEST_COUNT = Counter(
    "study_requests",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "study_duration_seconds",
    "HTTP request duration in seconds",
)
PREDICTION_COUNT = Counter(
    "study_predictions_total",
    "Total AI risk predictions made",
    ["model_version", "risk_level", "ood"],
)
PREDICTION_LATENCY = Histogram(
    "study_inference_seconds",
    "ML inference latency in seconds",
)
ACTIVE_MODEL_INFO = Gauge(
    "study_active_model_info",
    "Currently active ML model metadata",
    ["version", "name"],
)
