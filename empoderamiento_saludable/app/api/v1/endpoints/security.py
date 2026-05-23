from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db
from app.core.deps import get_current_user
from app.models.user import User
from pydantic import BaseModel
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import secrets
import hashlib

router = APIRouter(tags=["Security"])


def _naive_to_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class VulnerabilityScanRequest(BaseModel):
    target_url: Optional[str] = None
    scan_types: List[str] = ["xss", "sqli", "csrf", "idor"]


class SecurityHeadersResponse(BaseModel):
    present: dict
    missing: list
    score: int


async def get_current_user_dep(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


@router.get("/headers", response_model=SecurityHeadersResponse)
async def check_security_headers(request: Request):
    headers = dict(request.headers)
    required_headers = {
        "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff",
        "X-XSS-Protection": "1; mode=block",
        "Strict-Transport-Security": None,
        "Content-Security-Policy": None,
        "Referrer-Policy": None,
        "Permissions-Policy": None,
    }

    present = {}
    missing = []

    for header, expected in required_headers.items():
        header_key = header.lower().replace("-", "_")
        found = any(h.lower().replace("-", "_") == header_key for h in headers.keys())

        actual = headers.get(header) or headers.get(header.lower()) or headers.get(header.replace("-", "-"))

        if found:
            present[header] = actual if actual else "present"
        else:
            missing.append(header)

    score = int((len(present) / len(required_headers)) * 100)

    return SecurityHeadersResponse(present=present, missing=missing, score=score)


@router.get("/password-strength")
async def check_password_strength(
    password: str,
):
    import re
    score = 0
    feedback = []

    if len(password) >= 12:
        score += 25
    elif len(password) >= 8:
        score += 15
    else:
        feedback.append("La contrasena debe tener al menos 8 caracteres")

    if re.search(r"[A-Z]", password):
        score += 20
    else:
        feedback.append("Agrega mayusculas")

    if re.search(r"[a-z]", password):
        score += 15

    if re.search(r"\d", password):
        score += 20
    else:
        feedback.append("Agrega numeros")

    if re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        score += 20
    else:
        feedback.append("Agrega caracteres especiales")

    common_passwords = ["password", "12345678", "qwerty", "abc123", "monkey", "master", "admin123", "letmein"]
    if password.lower() in common_passwords:
        score = min(score, 20)
        feedback.append("Esta contrasena es muy comun")

    strength = "weak" if score < 40 else "medium" if score < 70 else "strong"

    return {
        "score": score,
        "strength": strength,
        "feedback": feedback,
    }


@router.get("/active-sessions")
async def get_active_sessions(
    current_user: User = Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    sessions = getattr(current_user, "active_sessions", []) or []
    return {
        "sessions": sessions,
        "total": len(sessions),
    }


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: str,
    current_user: User = Depends(get_current_user_dep),
):
    sessions = getattr(current_user, "active_sessions", []) or []
    sessions = [s for s in sessions if s.get("id") != session_id]
    setattr(current_user, "active_sessions", sessions)
    return {"message": "Sesion revocada"}


@router.post("/generate-api-key")
async def generate_api_key(
    current_user: User = Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    api_key = f"emp_{secrets.token_urlsafe(32)}"
    api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    return {
        "api_key": api_key,
        "api_key_hash": api_key_hash,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "warning": "Guarda esta clave. No se mostrara de nuevo.",
    }


@router.get("/login-history")
async def get_login_history(
    current_user: User = Depends(get_current_user_dep),
):
    history = getattr(current_user, "login_history", []) or []
    return {"history": history[-50:]}


@router.get("/audit-summary")
async def get_security_audit_summary(
    current_user: User = Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    from app.models.consent import AuditLog

    result = await db.execute(
        select(func.count(AuditLog.id)).where(
            AuditLog.user_id == str(current_user.id),
            AuditLog.created_at >= datetime.now(timezone.utc) - timedelta(days=30),
        )
    )
    total_events = result.scalar() or 0

    result2 = await db.execute(
        select(func.count(AuditLog.id)).where(
            AuditLog.user_id == str(current_user.id),
            AuditLog.action.in_(["login", "register"]),
            AuditLog.created_at >= datetime.now(timezone.utc) - timedelta(days=7),
        )
    )
    auth_events = result2.scalar() or 0

    return {
        "total_audit_events_30d": total_events,
        "auth_events_7d": auth_events,
        "last_activity": getattr(current_user, "last_activity", None),
        "account_age_days": (datetime.now(timezone.utc) - _naive_to_aware(current_user.created_at)).days if current_user.created_at else 0,
    }