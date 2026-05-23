import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import String, Boolean, DateTime, Text, ForeignKey, Enum as SQLEnum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
import enum

if TYPE_CHECKING:
    from app.models.user import User


class ConsentType(str, enum.Enum):
    HABEAS_DATA = "habeas_data"
    TREATMENT_DATA = "treatment_data"
    THIRD_PARTY_SHARING = "third_party_sharing"
    MARKETING = "marketing"


class ConsentStatus(str, enum.Enum):
    GRANTED = "granted"
    DENIED = "denied"
    REVOKED = "revoked"
    EXPIRED = "expired"





class Consent(Base):
    __tablename__ = "consents"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    consent_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="habeas_data, treatment_data, third_party_sharing, marketing"
    )

    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="granted",
        comment="granted, denied, revoked, expired"
    )

    version: Mapped[str] = mapped_column(
        String(20), nullable=False,
        comment="Versión de la política aceptada"
    )

    ip_address: Mapped[str | None] = mapped_column(
        String(45), nullable=True,
        comment="Dirección IP del consentidor (IPv4 o IPv6)"
    )
    user_agent: Mapped[str | None] = mapped_column(
        String(512), nullable=True,
        comment="User agent del navegador/cliente"
    )

    policy_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="URL de la políticaaccepted"
    )

    consent_text: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="Texto completo del consentimiento aceptado"
    )

    granted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])

    def revoke(self) -> None:
        self.status = "revoked"
        self.revoked_at = datetime.now(timezone.utc)

    def is_valid(self) -> bool:
        if self.status not in ("granted",):
            return False
        now = datetime.now(timezone.utc)
        if self.expires_at:
            exp = self.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp < now:
                self.status = "expired"
                return False
        return True


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True,
        comment="Null para request anónimos"
    )

    action: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
        comment="READ, CREATE, UPDATE, DELETE, LOGIN, LOGOUT, CONSENT_GIVEN"
    )

    resource_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True, index=True,
        comment="Patient, Observation, Medication, Consent, etc."
    )
    resource_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True,
        comment="ID específico del recurso"
    )

    ip_address: Mapped[str | None] = mapped_column(
        String(45), nullable=True
    )
    user_agent: Mapped[str | None] = mapped_column(
        String(512), nullable=True
    )
    request_method: Mapped[str | None] = mapped_column(
        String(10), nullable=True
    )
    request_path: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    request_body_hash: Mapped[str | None] = mapped_column(
        String(64), nullable=True,
        comment="SHA-256 hash del body (sin PII sensible)"
    )

    response_status: Mapped[int | None] = mapped_column(
        nullable=True
    )

    metadata_json: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="JSON con información adicional contexto"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )