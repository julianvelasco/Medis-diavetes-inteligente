from datetime import datetime, timezone
from typing import Annotated
import hashlib

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_active_user
from app.models.user import User
from app.repositories.consent_repository import ConsentRepository, AuditLogRepository
from app.schemas.consent import (
    ConsentGrant,
    ConsentResponse,
    ConsentListResponse,
    RevokeConsentRequest,
    AuditLogEntry,
    HabeasDataPolicy,
)


router = APIRouter(tags=["Consentimiento"])


@router.get("/policy", response_model=HabeasDataPolicy)
async def get_habeas_data_policy():
    return HabeasDataPolicy()


@router.post("/grant", response_model=ConsentResponse)
async def grant_consent(
    consent_in: ConsentGrant,
    current_user: Annotated[User, Depends(get_current_active_user)],
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if not consent_in.granted:
        consent = await ConsentRepository(db).create(
            user_id=current_user.id,
            consent_type=consent_in.consent_type,
            status="denied",
            version=consent_in.version,
            ip_address=consent_in.ip_address,
            user_agent=consent_in.user_agent,
            policy_url=consent_in.policy_url,
            consent_text=consent_in.consent_text,
            expires_at=consent_in.expires_at,
        )
        await db.commit()
        await AuditLogRepository(db).create(
            action="CONSENT_DENIED",
            user_id=current_user.id,
            resource_type="Consent",
            ip_address=str(request.client.host) if request.client else None,
            user_agent=request.headers.get("user-agent"),
            request_method="POST",
            request_path=str(request.url.path),
            metadata_json=f'{{"consent_type": "{consent_in.consent_type}"}}',
        )
        await db.commit()
        return ConsentResponse(
            id=consent.id, consent_type=consent.consent_type,
            status=consent.status, version=consent.version,
            granted_at=consent.granted_at, revoked_at=consent.revoked_at,
            expires_at=consent.expires_at, is_valid=False
        )

    existing = await ConsentRepository(db).get_active_by_user(
        current_user.id, consent_in.consent_type
    )
    if existing and existing.version == consent_in.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un consentimiento activo con esta versión",
        )

    if existing:
        existing.revoke()
        await db.flush()

    consent = await ConsentRepository(db).create(
        user_id=current_user.id,
        consent_type=consent_in.consent_type,
        status="granted",
        version=consent_in.version,
        ip_address=consent_in.ip_address or str(request.client.host) if request.client else None,
        user_agent=consent_in.user_agent or request.headers.get("user-agent"),
        policy_url=consent_in.policy_url,
        consent_text=consent_in.consent_text,
        expires_at=consent_in.expires_at or datetime(2099, 12, 31, tzinfo=timezone.utc),
    )
    await db.commit()

    await AuditLogRepository(db).create(
        action="CONSENT_GIVEN",
        user_id=current_user.id,
        resource_type="Consent",
        resource_id=consent.id,
        ip_address=str(request.client.host) if request.client else None,
        user_agent=request.headers.get("user-agent"),
        request_method="POST",
        request_path=str(request.url.path),
        metadata_json=f'{{"consent_type": "{consent_in.consent_type}", "version": "{consent_in.version}"}}',
    )
    await db.commit()

    return ConsentResponse(
        id=consent.id, consent_type=consent.consent_type,
        status=consent.status, version=consent.version,
        granted_at=consent.granted_at, revoked_at=consent.revoked_at,
        expires_at=consent.expires_at, is_valid=consent.is_valid()
    )


@router.get("/me", response_model=ConsentListResponse)
async def get_my_consents(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = ConsentRepository(db)
    consents = await repo.get_all_by_user(current_user.id)
    has_habeas = any(c.consent_type == "habeas_data" and c.status == "granted" for c in consents)

    return ConsentListResponse(
        consents=[
            ConsentResponse(
                id=c.id, consent_type=c.consent_type, status=c.status,
                version=c.version, granted_at=c.granted_at,
                revoked_at=c.revoked_at, expires_at=c.expires_at,
                is_valid=c.is_valid()
            ) for c in consents
        ],
        has_habeas_data=has_habeas,
    )


@router.post("/revoke", response_model=ConsentResponse)
async def revoke_consent(
    revoke_in: RevokeConsentRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = ConsentRepository(db)
    consent = await repo.revoke(current_user.id, revoke_in.consent_type)

    if not consent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró consentimiento activo para revocar",
        )

    await db.commit()

    await AuditLogRepository(db).create(
        action="CONSENT_REVOKED",
        user_id=current_user.id,
        resource_type="Consent",
        resource_id=consent.id,
        ip_address=str(request.client.host) if request.client else None,
        user_agent=request.headers.get("user-agent"),
        request_method="POST",
        request_path=str(request.url.path),
        metadata_json=f'{{"consent_type": "{revoke_in.consent_type}"}}',
    )
    await db.commit()

    return ConsentResponse(
        id=consent.id, consent_type=consent.consent_type,
        status=consent.status, version=consent.version,
        granted_at=consent.granted_at, revoked_at=consent.revoked_at,
        expires_at=consent.expires_at, is_valid=False
    )


@router.get("/audit/me", response_model=list[AuditLogEntry])
async def get_my_audit_log(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = AuditLogRepository(db)
    logs = await repo.get_by_user(current_user.id)
    return [AuditLogEntry(
        id=l.id, action=l.action, resource_type=l.resource_type,
        resource_id=l.resource_id, ip_address=l.ip_address,
        created_at=l.created_at, response_status=l.response_status
    ) for l in logs]


def _hash_body(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()