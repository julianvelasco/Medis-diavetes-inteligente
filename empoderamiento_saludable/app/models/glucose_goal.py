from datetime import datetime, timezone
import uuid

from sqlalchemy import String, Float, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class GlucoseGoal(Base):
    __tablename__ = "glucose_goals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    pre_meal_min: Mapped[float] = mapped_column(Float, default=80.0)
    pre_meal_max: Mapped[float] = mapped_column(Float, default=130.0)
    post_meal_max: Mapped[float] = mapped_column(Float, default=180.0)
    bedtime_min: Mapped[float] = mapped_column(Float, default=100.0)
    bedtime_max: Mapped[float] = mapped_column(Float, default=150.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))