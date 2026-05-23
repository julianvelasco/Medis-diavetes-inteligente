from anthropic import AsyncAnthropic
from functools import wraps
import time

from app.core.config import settings
from app.core.logging import get_logger
from app.services.redis_client import get_llm_cached_response, set_llm_cached_response


logger = get_logger(__name__)

_llm_latency = None
_llm_calls = None
_llm_cache_hits = None
_llm_cache_misses = None

def _get_metrics():
    global _llm_latency, _llm_calls, _llm_cache_hits, _llm_cache_misses
    if _llm_latency is None:
        from prometheus_client import Histogram, Counter
        _llm_latency = Histogram(
            "clinical_llm_latency_seconds",
            "LLM call latency in seconds",
            buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
        )
        _llm_calls = Counter(
            "clinical_llm_calls_total",
            "Total LLM API calls",
            ["status"],
        )
        _llm_cache_hits = Counter("llm_cache_hits_total", "Total LLM cache hits")
        _llm_cache_misses = Counter("llm_cache_misses_total", "Total LLM cache misses")
    return _llm_latency, _llm_calls, _llm_cache_hits, _llm_cache_misses


SYSTEM_PROMPT = """You are a clinical assistant for a diabetes self-management platform.
You have access to the patient's recent glucose readings and metadata.
Provide clear, actionable insights while emphasizing that this is not medical advice.
Never mention specific patient identifiers (names, IDs, dates of birth).
Always include a disclaimer that the user should consult their healthcare provider.
Be concise, supportive, and evidence-based."""


class ClinicalAnalyzer:
    def __init__(self):
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.anthropic_model

    async def analyze(self, user_id: str, question: str, metrics: list[dict], days: int = 7) -> str:
        if not metrics:
            return "No glucose data available for analysis. Please add your readings."

        cached = await get_llm_cached_response(user_id, question, days)
        if cached:
            logger.debug("llm_cache_hit_analyze", user_id=user_id[:8])
            try:
                _, _, hits, _ = _get_metrics()
                hits.inc()
            except Exception:
                pass
            return cached

        try:
            _, _, _, misses = _get_metrics()
            misses.inc()
        except Exception:
            pass

        start = time.perf_counter()
        metrics_str = "\n".join(
            f"- {m['datetime']}: {m['value']} {m['unit']} ({m.get('meal_context', 'N/A')}, {m.get('alert', 'N/A')})"
            for m in metrics[:20]
        )

        prompt = f"""Patient recent glucose readings (anonymized ID: {user_id[:8]}...):

{metrics_str}

Question: {question}

Provide a helpful, concise response."""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            result = response.content[0].text
            await set_llm_cached_response(user_id, question, days, result)

            elapsed = time.perf_counter() - start
            try:
                lat, calls, _, _ = _get_metrics()
                lat.observe(elapsed)
                calls.labels(status="success").inc()
            except Exception:
                pass
            return result
        except Exception as e:
            logger.error("llm_error", error=str(e), user_id=user_id)
            try:
                _, calls, _, _ = _get_metrics()
                calls.labels(status="error").inc()
            except Exception:
                pass
            return "Unable to generate insights at this time. Please try again later."

    async def generate_care_plan_insights(self, metrics: list[dict], medications: list[dict], patient_id: str = "unknown") -> str:
        cache_key_base = f"care_plan:{len(metrics)}:{len(medications)}"
        cached = await get_llm_cached_response(patient_id, cache_key_base, days=7)
        if cached:
            logger.debug("llm_cache_hit_care_plan", patient_id=patient_id[:8] if len(patient_id) > 8 else patient_id)
            try:
                _, _, hits, _ = _get_metrics()
                hits.inc()
            except Exception:
                pass
            return cached

        start = time.perf_counter()
        prompt = f"""Based on these anonymized patient metrics:

Glucose readings:
{chr(10).join(f"- {m['value']} {m['unit']} at {m['datetime']}" for m in metrics[:10])}

Medications:
{chr(10).join(f"- {med['name']} ({med.get('dosage', 'N/A')})" for med in medications)}

Provide 3-5 actionable tips for better diabetes management. Be specific and practical."""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            result = response.content[0].text
            await set_llm_cached_response(patient_id, cache_key_base, days=7, response=result)

            elapsed = time.perf_counter() - start
            try:
                lat, calls, _, _ = _get_metrics()
                lat.observe(elapsed)
                calls.labels(status="success").inc()
            except Exception:
                pass
            return result
        except Exception as e:
            logger.error("llm_care_plan_error", error=str(e))
            try:
                _, calls, _, _ = _get_metrics()
                calls.labels(status="error").inc()
            except Exception:
                pass
            return "Unable to generate care plan insights at this time."