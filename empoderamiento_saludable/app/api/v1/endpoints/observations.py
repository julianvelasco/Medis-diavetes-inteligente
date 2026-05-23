from typing import Annotated
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_active_user
from app.models.user import User
from app.repositories.glucose_repository import GlucoseRepository
from app.schemas.glucose import (
    GlucoseObservationCreate,
    GlucoseObservationResponse,
    GlucoseAlert,
    GlucoseHistoryResponse,
)


router = APIRouter()


@router.post("/", response_model=GlucoseObservationResponse, status_code=status.HTTP_201_CREATED)
async def create_observation(
    obs_in: GlucoseObservationCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = GlucoseRepository(db)
    obs = await repo.create(
        user_id=current_user.id,
        value=obs_in.value,
        effective_datetime=obs_in.effective_datetime,
        observation_type=obs_in.observation_type,
        meal_context=obs_in.meal_context,
        loinc_code=obs_in.loinc_code,
        unit=obs_in.unit,
    )
    await db.commit()

    try:
        from prometheus_client import Counter
        alert = obs.alert_level or "unknown"
        meal = obs_in.meal_context or "unspecified"
        Counter(
            "glucose_observations_total",
            "Total glucose observations recorded",
            ["meal_context", "alert_level"],
        ).labels(meal_context=meal, alert_level=alert).inc()
        Counter(
            "clinical_glucose_alerts_total",
            "Total glucose alerts sent",
            ["level", "status"],
        ).labels(level=alert, status="generated").inc()
    except Exception:
        pass

    push_subs = getattr(current_user, "push_subscriptions", []) or []
    if push_subs and obs.alert_level in ["critical", "warning"]:
        try:
            prefs = getattr(current_user, "notification_prefs", None) or {}
            should_send = (
                (obs.alert_level == "critical" and prefs.get("critical_glucose", True))
                or (obs.alert_level == "warning" and prefs.get("glucose_out_of_range", True))
            )
            if should_send:
                recommendations = {
                    "critical": "Contact your healthcare provider immediately or seek emergency care.",
                    "warning": "Consider checking your meal bolus or activity.",
                    "normal": "Continue monitoring as usual.",
                }
                from app.services.push_notifications import send_glucose_alert
                for sub in push_subs:
                    result = await send_glucose_alert(
                        sub,
                        int(obs.value),
                        obs.alert_level,
                        recommendations.get(obs.alert_level, ""),
                    )
                    if result is True:
                        try:
                            Counter(
                                "clinical_glucose_alerts_total",
                                "Total glucose alerts sent",
                                ["level", "status"],
                            ).labels(level=obs.alert_level, status="sent").inc()
                        except Exception:
                            pass
        except Exception as e:
            from app.core.logging import get_logger
            logger = get_logger(__name__)
            logger.error("push_notification_error", error=str(e))

    return obs


@router.get("/history", response_model=GlucoseHistoryResponse)
async def get_history(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=100, ge=1, le=500),
    before: datetime | None = None,
):
    repo = GlucoseRepository(db)
    items = await repo.get_by_user(current_user.id, limit=limit, before_datetime=before)
    total = await repo.count_by_user(current_user.id)
    return GlucoseHistoryResponse(
        items=[GlucoseObservationResponse.model_validate(o) for o in items],
        total=total,
    )


@router.get("/alerts/latest", response_model=GlucoseAlert | None)
async def get_latest_alert(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    repo = GlucoseRepository(db)
    items = await repo.get_by_user(current_user.id, limit=1)
    if not items:
        return None

    obs = items[0]
    level = obs.alert_level or obs.classify_alert()

    messages = {
        "critical": f"Glucose {obs.value} mg/dL requires immediate attention.",
        "warning": f"Glucose {obs.value} mg/dL is outside target range.",
        "normal": f"Glucose {obs.value} mg/dL is within target range.",
    }

    recommendations = {
        "critical": "Contact your healthcare provider immediately or seek emergency care.",
        "warning": "Consider checking your meal bolus or activity. Document the reading.",
        "normal": "Continue monitoring as usual.",
    }

    return GlucoseAlert(
        level=level,
        value=obs.value,
        message=messages.get(level, ""),
        recommendation=recommendations.get(level),
    )