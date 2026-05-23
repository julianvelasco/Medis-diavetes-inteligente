from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware

from app.middleware.audit import AuditMiddleware


def register_middleware(app: FastAPI) -> None:
    app.add_middleware(AuditMiddleware)