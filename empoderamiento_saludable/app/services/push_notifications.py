import asyncio
import json
from typing import Any

import aiohttp
from pywebpush import webpush, WebPushException

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

VAPID_PRIVATE_KEY = getattr(settings, "vapid_private_key", "")
VAPID_CLAIMS = {"sub": "mailto:admin@empoderamientosaludable.com"}


async def send_push_notification(
    subscription_info: dict[str, Any],
    payload: dict[str, Any],
) -> bool:
    endpoint = subscription_info.get("endpoint")
    keys = subscription_info.get("keys", {})

    if not endpoint:
        return False

    try:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: webpush(
                subscription_info={
                    "endpoint": endpoint,
                    "keys": keys,
                },
                data=json.dumps(payload),
                vapid_private_key=VAPID_PRIVATE_KEY,
                vapid_claims=VAPID_CLAIMS,
            ),
        )
        logger.info("push_notification_sent", endpoint=endpoint[:50] + "...")
        return True
    except WebPushException as e:
        logger.error("webpush_error", endpoint=endpoint[:50] + "...", error=str(e))
        if e.response and e.response.status == 410:
            return "gone"
        return False
    except Exception as e:
        logger.error("push_notification_error", error=str(e))
        return False


async def send_glucose_alert(
    subscription_info: dict[str, Any],
    value: int,
    alert_level: str,
    recommendation: str,
) -> bool:
    if alert_level == "critical":
        title = "🚨 ALERTA CRÍTICA DE GLUCOSA"
        body = f"Tu glucosa es {value} mg/dL. ¡Actúa inmediatamente!"
        tag = "glucose-critical"
        urgency = "critical"
    elif alert_level == "warning":
        title = "⚠️ Alerta de Glucosa"
        body = f"Tu glucosa está en {value} mg/dL. {recommendation}"
        tag = "glucose-alert"
        urgency = "high"
    else:
        return True

    payload = {
        "title": title,
        "body": body,
        "icon": "/icons/icon-192.png",
        "badge": "/icons/badge-72.png",
        "tag": tag,
        "data": {
            "url": "/dashboard/glucose",
            "value": value,
            "alert": alert_level,
        },
        "urgency": urgency,
    }

    return await send_push_notification(subscription_info, payload)


async def broadcast_to_user_subscriptions(
    user_subscriptions: list[dict[str, Any]],
    payload: dict[str, Any],
) -> dict[str, Any]:
    results = {"sent": 0, "failed": 0, "gone": 0}

    for sub in user_subscriptions:
        result = await send_push_notification(sub, payload)
        if result is True:
            results["sent"] += 1
        elif result == "gone":
            results["gone"] += 1
            logger.info("subscription_gone_removing", endpoint=sub.get("endpoint", "")[:30])
        else:
            results["failed"] += 1

    logger.info("broadcast_completed", **results)
    return results