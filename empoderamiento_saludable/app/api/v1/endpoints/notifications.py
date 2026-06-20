from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db, get_current_user
from app.core.config import settings
from app.models.user import User
from app.services.push_notifications import broadcast_to_user_subscriptions

router = APIRouter(tags=["notifications"])


class PushSubscription(BaseModel):
    endpoint: str
    keys: dict


class NotificationPreferencesUpdate(BaseModel):
    critical_glucose: Optional[bool] = None
    glucose_out_of_range: Optional[bool] = None
    daily_reminder: Optional[bool] = None
    medication_reminder: Optional[bool] = None
    weekly_report: Optional[bool] = None
    care_plan_update: Optional[bool] = None
    ai_insights: Optional[bool] = None
    prediction_alert: Optional[bool] = None
    reminder_time: Optional[str] = None
    reminder_interval_minutes: Optional[int] = Field(None, ge=30, le=480)


class NotificationPreferencesResponse(BaseModel):
    critical_glucose: bool = True
    glucose_out_of_range: bool = True
    daily_reminder: bool = False
    medication_reminder: bool = True
    weekly_report: bool = True
    care_plan_update: bool = True
    ai_insights: bool = True
    prediction_alert: bool = False
    reminder_time: Optional[str] = "08:00"
    reminder_interval_minutes: int = 180

    class Config:
        from_attributes = True


async def get_current_user_db(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


@router.get("/preferences", response_model=dict)
async def get_preferences(
    request: Request,
    current_user: User = Depends(get_current_user_db),
):
    prefs = getattr(current_user, "notification_prefs", None) or {}
    default_prefs = {
        "critical_glucose": True,
        "glucose_out_of_range": True,
        "daily_reminder": False,
        "medication_reminder": True,
        "weekly_report": True,
        "care_plan_update": True,
        "ai_insights": True,
        "prediction_alert": False,
        "reminder_time": "08:00",
        "reminder_interval_minutes": 180,
    }
    return {"data": {**default_prefs, **prefs}}


@router.patch("/preferences", response_model=dict)
async def update_preferences(
    prefs: NotificationPreferencesUpdate,
    current_user: User = Depends(get_current_user_db),
):
    update_data = prefs.model_dump(exclude_unset=True)
    current_prefs = getattr(current_user, "notification_prefs", None) or {}
    current_prefs.update(update_data)
    setattr(current_user, "notification_prefs", current_prefs)
    return {"data": current_prefs}


@router.post("/push/register", response_model=dict)
async def register_push_subscription(
    subscription: PushSubscription,
    current_user: User = Depends(get_current_user_db),
):
    push_subs = getattr(current_user, "push_subscriptions", []) or []
    sub_dict = {
        "endpoint": subscription.endpoint,
        "keys": subscription.keys,
        "created_at": datetime.utcnow().isoformat(),
    }
    existing = [s for s in push_subs if s["endpoint"] == subscription.endpoint]
    if not existing:
        push_subs.append(sub_dict)
    setattr(current_user, "push_subscriptions", push_subs)
    return {"message": "Suscripcion push registrada exitosamente"}


@router.delete("/push/unregister", response_model=dict)
async def unregister_push_subscription(
    current_user: User = Depends(get_current_user_db),
):
    setattr(current_user, "push_subscriptions", [])
    return {"message": "Suscripcion push eliminada"}


@router.get("/push/vapid-key")
async def get_vapid_public_key():
    return {"public_key": settings.vapid_public_key}


@router.post("/test")
async def send_test_notification(
    current_user: User = Depends(get_current_user_db),
):
    push_subs = getattr(current_user, "push_subscriptions", []) or []
    if not push_subs:
        raise HTTPException(status_code=400, detail="No hay suscripción push activa en tu cuenta. Regístrala primero en la sección de notificaciones.")
    
    payload = {
        "title": "Prueba de Recordatorios Medi ⏰",
        "body": "¡Tu suscripción está activa! Recibirás notificaciones automáticas para tus mediciones de glucosa y medicinas.",
        "icon": "/icons/icon-192.png",
        "badge": "/icons/badge-72.png",
        "tag": "medi-test",
        "data": {
            "url": "/dashboard/medications",
        }
    }
    await broadcast_to_user_subscriptions(push_subs, payload)
    return {"message": "Notificación de prueba enviada exitosamente"}