from typing import Annotated
from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_active_user
from app.models.user import User
from app.repositories.glucose_repository import GlucoseRepository
from app.services.ai.clinical_analyzer import ClinicalAnalyzer


router = APIRouter()


class AIInsightRequest(BaseModel):
    question: str = Field(alias="query")

    model_config = {"populate_by_name": True}


class AIInsightResponse(BaseModel):
    answer: str
    disclaimer: str = "This information is for educational purposes only and does not replace professional medical advice."
    sources: list[str] | None = None


@router.post("/insights", response_model=AIInsightResponse)
async def get_clinical_insight(
    request: AIInsightRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    # Acepta tanto { "query": "..." } como { "question": "..." }
    question = request.question
    repo = GlucoseRepository(db)
    observations = await repo.get_by_user(current_user.id, limit=50)

    metrics = [
        {
            "value": o.value,
            "unit": o.unit,
            "datetime": o.effective_datetime.isoformat(),
            "meal_context": o.meal_context,
            "type": o.observation_type,
            "alert": o.alert_level,
        }
        for o in observations
    ]

    analyzer = ClinicalAnalyzer()
    answer = await analyzer.analyze(user_id=current_user.id, question=request.question, metrics=metrics)

    return AIInsightResponse(answer=answer)


@router.get("/summary")
async def get_clinical_summary(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = GlucoseRepository(db)
    observations = await repo.get_by_user(current_user.id, limit=100)

    if not observations:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No observations found",
        )

    values = [o.value for o in observations]
    avg_glucose = sum(values) / len(values)
    min_glucose = min(values)
    max_glucose = max(values)

    critical_count = sum(1 for o in observations if o.alert_level == "critical")
    warning_count = sum(1 for o in observations if o.alert_level == "warning")
    normal_count = sum(1 for o in observations if o.alert_level == "normal")

    return {
        "period": f"Last {len(observations)} readings",
        "average_glucose": round(avg_glucose, 1),
        "min_glucose": min_glucose,
        "max_glucose": max_glucose,
        "readings_count": len(observations),
        "alert_summary": {
            "critical": critical_count,
            "warning": warning_count,
            "normal": normal_count,
        },
        "estimated_hba1c": round((avg_glucose + 109.3) / 30.6, 1) if avg_glucose > 0 else None,
    }