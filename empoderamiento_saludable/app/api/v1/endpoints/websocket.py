from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from typing import Dict, List
import asyncio
import json
from datetime import datetime, timezone
from app.core.security import decode_token, get_current_user_from_token
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.db.session import AsyncSessionLocal
from app.services.redis_client import (
    publish_glucose_reading,
    start_pubsub_background,
    stop_all_pubsub,
)

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def broadcast_to_user(self, user_id: str, message: dict):
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass

    async def broadcast_all(self, message: dict, exclude_users: List[str] = None):
        for user_id, connections in self.active_connections.items():
            if exclude_users and user_id in exclude_users:
                continue
            for connection in connections:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_json(message)
        except Exception:
            pass


manager = ConnectionManager()

ALERT_THRESHOLDS = {
    "critical_low": 54,
    "warning_low": 70,
    "warning_high": 180,
    "critical_high": 250,
}


def classify_glucose(value: float) -> str:
    if value < ALERT_THRESHOLDS["critical_low"]:
        return "critical"
    elif value < ALERT_THRESHOLDS["warning_low"]:
        return "warning_low"
    elif value > ALERT_THRESHOLDS["critical_high"]:
        return "critical"
    elif value > ALERT_THRESHOLDS["warning_high"]:
        return "warning_high"
    return "normal"


@router.websocket("/ws/glucose/{token}")
async def glucose_websocket(websocket: WebSocket, token: str):
    try:
        user = await get_current_user_from_token(token)
        user_id = str(user.id)
        patient_id = str(user.fhir_patient_id) if user.fhir_patient_id else user_id
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    await manager.connect(websocket, user_id)

    async def redis_callback(data: dict):
        await manager.broadcast_to_user(user_id, data)

    pubsub_task = start_pubsub_background(patient_id, redis_callback)

    try:
        await websocket.send_json({
            "type": "connected",
            "user_id": user_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "Conectado al stream de glucosa en tiempo real",
        })

        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                msg_type = payload.get("type")

                if msg_type == "glucose_reading":
                    value = float(payload.get("value", 0))
                    timestamp = payload.get("timestamp", datetime.now(timezone.utc).isoformat())
                    alert = classify_glucose(value)

                    alert_message = {
                        "type": "glucose_reading",
                        "value": value,
                        "timestamp": timestamp,
                        "alert": alert,
                        "server_timestamp": datetime.now(timezone.utc).isoformat(),
                    }

                    if alert in ["warning_low", "warning_high"]:
                        alert_message["notification"] = {
                            "title": "Alerta de Glucosa",
                            "body": f"Tu glucosa esta a {value} mg/dL ({'baja' if alert == 'warning_low' else 'alta'}). " +
                                    "Revisa tu estado y toma las precauciones necesarias.",
                            "tag": "glucose-alert",
                            "data": {"url": "/dashboard/glucose", "value": value, "alert": alert},
                        }
                    elif alert == "critical":
                        alert_message["notification"] = {
                            "title": "ALERTA CRITICA",
                            "body": f"Glucosa criticamente {'baja' if value < 54 else 'alta'}: {value} mg/dL. " +
                                    "Actua inmediatamente y busca ayuda si es necesario.",
                            "tag": "glucose-critical",
                            "requireInteraction": True,
                            "data": {"url": "/dashboard/glucose", "value": value, "alert": alert},
                        }

                    await manager.broadcast_to_user(user_id, alert_message)
                    await publish_glucose_reading(patient_id, alert_message)

                elif msg_type == "ping":
                    await manager.send_personal_message({
                        "type": "pong",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }, websocket)

                elif msg_type == "subscribe_predictions":
                    await manager.send_personal_message({
                        "type": "predictions_subscribed",
                        "horizon_minutes": payload.get("horizon_minutes", 30),
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }, websocket)

            except json.JSONDecodeError:
                await manager.send_personal_message({
                    "type": "error",
                    "message": "Formato JSON invalido",
                }, websocket)

    except WebSocketDisconnect:
        pubsub_task.cancel()
        manager.disconnect(websocket, user_id)
        await manager.broadcast_to_user(user_id, {
            "type": "disconnected",
            "user_id": user_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    except Exception:
        pubsub_task.cancel()
        manager.disconnect(websocket, user_id)


@router.get("/status")
async def websocket_status():
    return {
        "status": "available",
        "active_connections": sum(len(c) for c in manager.active_connections.values()),
        "connected_users": len(manager.active_connections),
    }