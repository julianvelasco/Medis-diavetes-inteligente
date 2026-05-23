from contextlib import asynccontextmanager
import os
from pathlib import Path

# Load .env file before any imports
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    from dotenv import load_dotenv
    load_dotenv(env_path)
from datetime import datetime, timezone

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.api.v1.router import api_router
from app.middleware.audit import AuditMiddleware
from app.middleware.rate_limit import setup_rate_limiting, limiter
from app.middleware.metrics import setup_metrics


setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("app_startup", app_name=settings.app_name, env=settings.app_env)
    try:
        from app.services.redis_client import get_redis, close_redis
        r = await get_redis()
        await r.ping()
        logger.info("redis_ping_ok")
        close_fn = close_redis
    except Exception as e:
        logger.warning("redis_not_available_startup", error=str(e))
        close_fn = None
    yield
    if close_fn:
        try:
            await close_fn()
        except Exception:
            pass
    logger.info("app_shutdown", app_name=settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        description="Plataforma de autogestión de diabetes con interoperabilidad FHIR R4",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    setup_middlewares(app)
    setup_rate_limiting(app)
    setup_exception_handlers(app)
    setup_metrics(app)

    app.include_router(api_router, prefix="/api/v1")

    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "app": settings.app_name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    return app


def setup_middlewares(app: FastAPI) -> None:
    app.add_middleware(AuditMiddleware)

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        import uuid
        request_id = request.headers.get("X-Request-ID") or request.headers.get("x-request-id") or str(uuid.uuid4())
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["X-Request-ID"] = request_id
        return response


def setup_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error("unhandled_exception", exc=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "type": "about:blank",
                "title": "Internal Server Error",
                "status": 500,
                "detail": "An unexpected error occurred",
                "instance": str(request.url.path),
            },
        )


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=settings.debug,
    )