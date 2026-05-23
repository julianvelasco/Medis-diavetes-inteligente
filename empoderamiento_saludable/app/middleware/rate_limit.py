try:
    from slowapi import Limiter
    from slowapi.util import get_remote_address
    from slowapi.middleware import SlowAPIMiddleware
    from slowapi.errors import RateLimitExceeded
    _SLOWAPI_AVAILABLE = True
except ImportError:
    from unittest.mock import MagicMock
    Limiter = MagicMock()
    get_remote_address = MagicMock(return_value="127.0.0.1")
    SlowAPIMiddleware = MagicMock()
    RateLimitExceeded = Exception
    _SLOWAPI_AVAILABLE = False

from fastapi import Request
from fastapi.responses import JSONResponse


limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])

RATE_LIMITS = {
    "/api/v1/auth/register": "5/minute",
    "/api/v1/auth/token": "10/minute",
    "/api/v1/glucose/": "120/minute",
    "/api/v1/cgm/ingest": "60/minute",
    "/api/v1/ai/clinical-insights": "20/minute",
    "/api/v1/predictions/glucose": "30/minute",
    "/health": "300/minute",
}

EXEMPT_PATHS = ["/docs", "/redoc", "/openapi.json"]


def setup_rate_limiting(app):
    if _SLOWAPI_AVAILABLE:
        app.add_middleware(SlowAPIMiddleware)
    app.state.limiter = limiter

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        return JSONResponse(
            status_code=429,
            content={
                "detail": "Demasiadas solicitudes. Por favor espere antes de intentarlo de nuevo.",
                "retry_after": getattr(exc, "retry_after", 60),
            },
            headers={"Retry-After": str(getattr(exc, "retry_after", 60))},
        )

    @app.middleware("http")
    async def add_rate_limit_headers(request: Request, call_next):
        response = await call_next(request)
        if hasattr(request.state, "rate_limit"):
            response.headers["X-RateLimit-Limit"] = str(request.state.rate_limit)
        return response

    return limiter