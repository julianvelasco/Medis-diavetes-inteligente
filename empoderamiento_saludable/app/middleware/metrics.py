from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import Counter, Histogram, Gauge
from functools import wraps

from app.core.logging import get_logger

logger = get_logger(__name__)

CLINICAL_ALERTS_TOTAL = Counter(
    "clinical_glucose_alerts_total",
    "Total glucose alerts sent",
    ["level", "status"],
)

CLINICAL_CGM_READINGS_TOTAL = Counter(
    "clinical_cgm_readings_processed_total",
    "Total CGM readings processed",
    ["source", "status"],
)

CLINICAL_LLM_CALLS_TOTAL = Counter(
    "clinical_llm_calls_total",
    "Total LLM API calls",
    ["status"],
)

LLM_LATENCY_SECONDS = Histogram(
    "clinical_llm_latency_seconds",
    "LLM call latency in seconds",
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
)

CLINICAL_PREDICTIONS_TOTAL = Counter(
    "clinical_predictions_total",
    "Total ML glucose predictions",
    ["horizon_minutes", "status"],
)

FHIR_OPERATIONS_TOTAL = Counter(
    "clinical_fhir_operations_total",
    "Total FHIR server operations",
    ["operation", "resource", "status"],
)

AUTH_TOKENS_TOTAL = Counter(
    "auth_tokens_total",
    "Total authentication tokens issued",
    ["type"],
)

REDIS_OPERATIONS_TOTAL = Counter(
    "redis_operations_total",
    "Total Redis operations",
    ["operation", "status"],
)

LLM_CACHE_HITS = Counter(
    "llm_cache_hits_total",
    "Total LLM cache hits",
)

LLM_CACHE_MISSES = Counter(
    "llm_cache_misses_total",
    "Total LLM cache misses",
)

WEBSOCKET_CONNECTIONS_TOTAL = Counter(
    "websocket_connections_total",
    "Total WebSocket connections",
    ["status"],
)

API_ERRORS_TOTAL = Counter(
    "api_errors_total",
    "Total API errors by endpoint and type",
    ["endpoint", "method", "error_type"],
)

GLUCOSE_OBSERVATIONS_TOTAL = Counter(
    "glucose_observations_total",
    "Total glucose observations recorded",
    ["meal_context", "alert_level"],
)

MEDICATIONS_TOTAL = Counter(
    "medications_total",
    "Total medication operations",
    ["operation", "is_insulin"],
)


def setup_metrics(app):
    Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        should_instrument_requests_inprogress=True,
        excluded_handlers=["/health", "/docs", "/openapi.json", "/redoc"],
        inprogress_name="http_requests_inprogress",
        inprogress_labels=True,
    ).instrument(app).expose(app, endpoint="/metrics", include_in_schema=True)
    logger.info("metrics_instrumented")