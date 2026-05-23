import time
from typing import Callable
import hashlib
import json

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger

logger = get_logger(__name__)

_api_errors = None

def _get_api_errors():
    global _api_errors
    if _api_errors is None:
        from prometheus_client import Counter
        _api_errors = Counter(
            "api_errors_total",
            "Total API errors by endpoint and type",
            ["endpoint", "method", "error_type"],
        )
    return _api_errors


SENSITIVE_PATHS = ["/auth/token", "/auth/register"]
SENSITIVE_BODY_KEYS = ["password", "hashed_password", "email", "full_name", "token", "access_token", "refresh_token"]


def _mask_sensitive_data(data: dict) -> dict:
    masked = {}
    for key, value in data.items():
        lower_key = key.lower()
        if any(s in lower_key for s in SENSITIVE_BODY_KEYS):
            masked[key] = "[REDACTED]"
        elif isinstance(value, dict):
            masked[key] = _mask_sensitive_data(value)
        else:
            masked[key] = value
    return masked


def _safe_body_hash(body: bytes | None) -> str | None:
    if not body:
        return None
    try:
        data = json.loads(body.decode("utf-8", errors="ignore"))
        masked = _mask_sensitive_data(data)
        clean = json.dumps(masked, sort_keys=True).encode()
        return hashlib.sha256(clean).hexdigest()
    except Exception:
        return hashlib.sha256(body).hexdigest()[:32]


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.perf_counter()

        path = request.url.path
        method = request.method

        if path.startswith("/health") or path.startswith("/docs") or path.startswith("/openapi"):
            return await call_next(request)

        user_id: str | None = None
        try:
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]
                from app.core.security import decode_token
                payload = decode_token(token)
                if payload:
                    user_id = payload.get("sub")
        except Exception:
            pass

        body = None
        try:
            body = await request.body()
            request._body = body
        except Exception:
            pass

        body_hash = _safe_body_hash(body)

        response = await call_next(request)

        duration_ms = (time.perf_counter() - start_time) * 1000

        log_data = {
            "user_id": user_id,
            "action": f"{method}",
            "resource_type": self._extract_resource_type(path),
            "resource_id": self._extract_resource_id(path),
            "ip_address": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent"),
            "request_method": method,
            "request_path": path,
            "request_body_hash": body_hash,
            "response_status": response.status_code,
            "duration_ms": round(duration_ms, 2),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

        if response.status_code >= 400:
            logger.warning("audit_http_error", **log_data)
            try:
                errors_counter = _get_api_errors()
                path_parts = [p for p in path.split("/") if p]
                endpoint = "/".join(path_parts[-2:]) if len(path_parts) >= 2 else path
                errors_counter.labels(
                    endpoint=endpoint,
                    method=method,
                    error_type=f"{response.status_code // 100}xx",
                ).inc()
            except Exception:
                pass
        elif user_id:
            logger.info("audit_http", **log_data)
        else:
            logger.info("audit_http_anonymous", **log_data)

        return response

    def _extract_resource_type(self, path: str) -> str | None:
        parts = [p for p in path.split("/") if p]
        if len(parts) >= 3:
            return parts[-1] if not self._looks_like_id(parts[-1]) else parts[-2]
        return None

    def _extract_resource_id(self, path: str) -> str | None:
        parts = [p for p in path.split("/") if p]
        for part in parts:
            if self._looks_like_id(part):
                return part
        return None

    def _looks_like_id(self, part: str) -> bool:
        return (
            len(part) > 20
            or part.count("-") == 4
            or part.isdigit()
        )