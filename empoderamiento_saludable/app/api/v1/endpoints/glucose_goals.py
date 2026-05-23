from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.models.glucose_goal import GlucoseGoal


router = APIRouter(prefix="/glucose-goals", tags=["glucose-goals"])


class GlucoseGoalCreate(BaseModel):
    pre_meal_min: float = Field(default=80.0, ge=50, le=150)
    pre_meal_max: float = Field(default=130.0, ge=50, le=200)
    post_meal_max: float = Field(default=180.0, ge=50, le=300)
    bedtime_min: float = Field(default=100.0, ge=50, le=200)
    bedtime_max: float = Field(default=150.0, ge=50, le=250)


class GlucoseGoalUpdate(BaseModel):
    pre_meal_min: float | None = Field(default=None, ge=50, le=150)
    pre_meal_max: float | None = Field(default=None, ge=50, le=200)
    post_meal_max: float | None = Field(default=None, ge=50, le=300)
    bedtime_min: float | None = Field(default=None, ge=50, le=200)
    bedtime_max: float | None = Field(default=None, ge=50, le=250)


class GlucoseGoalResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    pre_meal_min: float
    pre_meal_max: float
    post_meal_max: float
    bedtime_min: float
    bedtime_max: float
    created_at: datetime
    updated_at: datetime


@router.post("/", response_model=GlucoseGoalResponse, status_code=status.HTTP_201_CREATED)
async def create_goals(
    body: GlucoseGoalCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(GlucoseGoal).where(GlucoseGoal.user_id == current_user.id))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Ya tienes metas configuradas. Usa PUT para actualizar.")

    goals = GlucoseGoal(
        user_id=current_user.id,
        pre_meal_min=body.pre_meal_min,
        pre_meal_max=body.pre_meal_max,
        post_meal_max=body.post_meal_max,
        bedtime_min=body.bedtime_min,
        bedtime_max=body.bedtime_max,
    )
    db.add(goals)
    await db.commit()
    await db.refresh(goals)
    return goals


@router.get("/", response_model=GlucoseGoalResponse)
async def get_goals(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(GlucoseGoal).where(GlucoseGoal.user_id == current_user.id))
    goals = result.scalar_one_or_none()
    if not goals:
        return GlucoseGoalResponse(
            id=current_user.id,
            pre_meal_min=80.0,
            pre_meal_max=130.0,
            post_meal_max=180.0,
            bedtime_min=100.0,
            bedtime_max=150.0,
            created_at=current_user.created_at,
            updated_at=current_user.updated_at,
        )
    return goals


@router.put("/", response_model=GlucoseGoalResponse)
async def update_goals(
    body: GlucoseGoalUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(GlucoseGoal).where(GlucoseGoal.user_id == current_user.id))
    goals = result.scalar_one_or_none()
    if not goals:
        goals = GlucoseGoal(user_id=current_user.id)
        db.add(goals)

    if body.pre_meal_min is not None:
        goals.pre_meal_min = body.pre_meal_min
    if body.pre_meal_max is not None:
        goals.pre_meal_max = body.pre_meal_max
    if body.post_meal_max is not None:
        goals.post_meal_max = body.post_meal_max
    if body.bedtime_min is not None:
        goals.bedtime_min = body.bedtime_min
    if body.bedtime_max is not None:
        goals.bedtime_max = body.bedtime_max

    goals.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(goals)
    return goals