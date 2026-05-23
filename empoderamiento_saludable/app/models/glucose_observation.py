import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import String, Float, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.user import User


class DiabetesType(str, Enum):
    TYPE_1 = "type_1"
    TYPE_2 = "type_2"
    PREDIABETES = "prediabetes"
    GESTATIONAL = "gestational"
    OTHER = "other"


class GlucoseObservation(Base):
    __tablename__ = "glucose_observations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    fhir_observation_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), default="mg/dL")
    effective_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    observation_type: Mapped[str] = mapped_column(
        String(50),
        default="capillary",
        comment="capillary, cgm, laboratory"
    )
    meal_context: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="fasting, preprandial, postprandial, bedtime"
    )
    loinc_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    alert_level: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        comment="normal, warning, critical"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="glucose_observations")

    __table_args__ = (
        Index("ix_glucose_patient_datetime", "user_id", "effective_datetime"),
    )

    def classify_alert(self) -> str:
        if self.value < 54:
            return "critical"
        if self.value < 70:
            return "warning"
        if self.value <= 180:
            return "normal"
        if self.value <= 250:
            return "warning"
        return "critical"