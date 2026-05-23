from datetime import datetime, timezone

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.consent import Consent, AuditLog


class ConsentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        user_id: str,
        consent_type: str,
        status: str,
        version: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
        policy_url: str | None = None,
        consent_text: str | None = None,
        expires_at: datetime | None = None,
    ) -> Consent:
        consent = Consent(
            user_id=user_id,
            consent_type=consent_type,
            status=status,
            version=version,
            ip_address=ip_address,
            user_agent=user_agent,
            policy_url=policy_url,
            consent_text=consent_text,
            granted_at=datetime.now(timezone.utc) if status == "granted" else None,
            expires_at=expires_at,
        )
        self.db.add(consent)
        await self.db.flush()
        await self.db.refresh(consent)
        return consent

    async def get_active_by_user(
        self, user_id: str, consent_type: str
    ) -> Consent | None:
        result = await self.db.execute(
            select(Consent).where(
                and_(
                    Consent.user_id == user_id,
                    Consent.consent_type == consent_type,
                    Consent.status == "granted",
                )
            ).order_by(Consent.created_at.desc())
        )
        return result.scalar_one_or_none()

    async def get_all_by_user(self, user_id: str) -> list[Consent]:
        result = await self.db.execute(
            select(Consent)
            .where(Consent.user_id == user_id)
            .order_by(Consent.created_at.desc())
        )
        return list(result.scalars().all())

    async def revoke(self, user_id: str, consent_type: str) -> Consent | None:
        consent = await self.get_active_by_user(user_id, consent_type)
        if consent:
            consent.revoke()
            await self.db.flush()
            await self.db.refresh(consent)
        return consent


class AuditLogRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        action: str,
        user_id: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        request_method: str | None = None,
        request_path: str | None = None,
        request_body_hash: str | None = None,
        response_status: int | None = None,
        metadata_json: str | None = None,
    ) -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            request_method=request_method,
            request_path=request_path,
            request_body_hash=request_body_hash,
            response_status=response_status,
            metadata_json=metadata_json,
        )
        self.db.add(log)
        await self.db.flush()
        return log

    async def get_by_user(
        self, user_id: str, limit: int = 100
    ) -> list[AuditLog]:
        result = await self.db.execute(
            select(AuditLog)
            .where(AuditLog.user_id == user_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_recent(self, limit: int = 100) -> list[AuditLog]:
        result = await self.db.execute(
            select(AuditLog)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())