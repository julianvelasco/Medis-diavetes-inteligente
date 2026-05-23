from datetime import datetime
from typing import Sequence

from sqlalchemy import select, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.glucose_observation import GlucoseObservation


class GlucoseRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        user_id: str,
        value: float,
        effective_datetime: datetime,
        observation_type: str = "capillary",
        meal_context: str | None = None,
        loinc_code: str | None = None,
        unit: str = "mg/dL",
    ) -> GlucoseObservation:
        obs = GlucoseObservation(
            user_id=user_id,
            value=value,
            unit=unit,
            effective_datetime=effective_datetime,
            observation_type=observation_type,
            meal_context=meal_context,
            loinc_code=loinc_code,
        )
        obs.alert_level = obs.classify_alert()
        self.db.add(obs)
        await self.db.flush()
        await self.db.refresh(obs)
        return obs

    async def get_by_user(
        self,
        user_id: str,
        limit: int = 100,
        before_datetime: datetime | None = None,
    ) -> Sequence[GlucoseObservation]:
        conditions = [GlucoseObservation.user_id == user_id]
        if before_datetime:
            conditions.append(GlucoseObservation.effective_datetime < before_datetime)

        result = await self.db.execute(
            select(GlucoseObservation)
            .where(and_(*conditions))
            .order_by(desc(GlucoseObservation.effective_datetime))
            .limit(limit)
        )
        return result.scalars().all()

    async def get_by_id(self, obs_id: str) -> GlucoseObservation | None:
        result = await self.db.get(GlucoseObservation, obs_id)
        return result

    async def count_by_user(self, user_id: str) -> int:
        from sqlalchemy import func, select
        result = await self.db.execute(
            select(func.count(GlucoseObservation.id)).where(GlucoseObservation.user_id == user_id)
        )
        return result.scalar_one() or 0