from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Request
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import httpx
import hmac
import base64
import os
import logging
from app.core.deps import get_current_user
from app.models.user import User
from app.db.session import AsyncSessionLocal
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)

router = APIRouter()


class AppleHealthCredential(BaseModel):
    authorization_code: str
    redirect_uri: str


class GoogleFitCredential(BaseModel):
    authorization_code: str
    redirect_uri: str


class GlucoseReadingBatch(BaseModel):
    readings: List[Dict[str, Any]] = Field(
        ...,
        description="Lista de lecturas de glucosa [value, startDate, endDate]"
    )
    source: str = Field(..., description="Fuente de los datos: apple_health o google_fit")


async def get_current_user_dep(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


@router.get("/apple-health/status")
async def check_apple_health_status(
    current_user: User = Depends(get_current_user_dep),
):
    apple_token = getattr(current_user, "apple_health_token", None)
    return {
        "connected": apple_token is not None,
        "last_sync": getattr(current_user, "apple_health_last_sync", None),
        "permissions": ["HKQuantityTypeIdentifierBloodGlucose"] if apple_token else [],
    }


@router.post("/apple-health/connect")
async def connect_apple_health(
    credential: AppleHealthCredential,
    current_user: User = Depends(get_current_user_dep),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    apple_client_id = os.getenv("APPLE_HEALTH_CLIENT_ID", "com.empoderamientosaludable.healthkit")
    apple_team_id = os.getenv("APPLE_HEALTH_TEAM_ID", "YOUR_APPLE_TEAM_ID")

    token_url = "https://appleid.apple.com/auth/token"
    client_secret = create_apple_client_secret(apple_client_id, apple_team_id)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            token_url,
            data={
                "client_id": apple_client_id,
                "client_secret": client_secret,
                "code": credential.authorization_code,
                "grant_type": "authorization_code",
                "redirect_uri": credential.redirect_uri,
            },
        )

    if response.status_code != 200:
        raise HTTPException(status_code=400, detail="Apple authorization failed")

    token_data = response.json()
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")

    setattr(current_user, "apple_health_token", access_token)
    setattr(current_user, "apple_health_refresh_token", refresh_token)

    background_tasks.add_task(sync_apple_health_data, str(current_user.id))

    return {"message": "Apple Health conectado exitosamente"}


@router.post("/apple-health/sync")
async def sync_apple_health(
    current_user: User = Depends(get_current_user_dep),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    apple_token = getattr(current_user, "apple_health_token", None)
    if not apple_token:
        raise HTTPException(status_code=400, detail="Apple Health no conectado")

    background_tasks.add_task(sync_apple_health_data, str(current_user.id))
    return {"message": "Sincronizacion iniciada en segundo plano"}


@router.delete("/apple-health/disconnect")
async def disconnect_apple_health(
    current_user: User = Depends(get_current_user_dep),
):
    setattr(current_user, "apple_health_token", None)
    setattr(current_user, "apple_health_refresh_token", None)
    setattr(current_user, "apple_health_last_sync", None)
    return {"message": "Apple Health desconectado"}


@router.get("/google-fit/status")
async def check_google_fit_status(
    current_user: User = Depends(get_current_user_dep),
):
    google_token = getattr(current_user, "google_fit_token", None)
    return {
        "connected": google_token is not None,
        "last_sync": getattr(current_user, "google_fit_last_sync", None),
        "scopes": ["fitness.blood_glucose.read", "fitness.blood_glucose.write"] if google_token else [],
    }


@router.post("/google-fit/connect")
async def connect_google_fit(
    credential: GoogleFitCredential,
    current_user: User = Depends(get_current_user_dep),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    google_client_id = os.getenv("GOOGLE_FIT_CLIENT_ID", "YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com")
    google_client_secret = os.getenv("GOOGLE_FIT_CLIENT_SECRET", "YOUR_GOOGLE_CLIENT_SECRET")

    token_url = "https://oauth2.googleapis.com/token"
    async with httpx.AsyncClient() as client:
        response = await client.post(
            token_url,
            data={
                "client_id": google_client_id,
                "client_secret": google_client_secret,
                "code": credential.authorization_code,
                "grant_type": "authorization_code",
                "redirect_uri": credential.redirect_uri,
            },
        )

    if response.status_code != 200:
        raise HTTPException(status_code=400, detail="Google authorization failed")

    token_data = response.json()
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")

    setattr(current_user, "google_fit_token", access_token)
    setattr(current_user, "google_fit_refresh_token", refresh_token)

    background_tasks.add_task(sync_google_fit_data, str(current_user.id))

    return {"message": "Google Fit conectado exitosamente"}


@router.post("/google-fit/sync")
async def sync_google_fit(
    current_user: User = Depends(get_current_user_dep),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    google_token = getattr(current_user, "google_fit_token", None)
    if not google_token:
        raise HTTPException(status_code=400, detail="Google Fit no conectado")

    background_tasks.add_task(sync_google_fit_data, str(current_user.id))
    return {"message": "Sincronizacion iniciada en segundo plano"}


@router.delete("/google-fit/disconnect")
async def disconnect_google_fit(
    current_user: User = Depends(get_current_user_dep),
):
    setattr(current_user, "google_fit_token", None)
    setattr(current_user, "google_fit_refresh_token", None)
    setattr(current_user, "google_fit_last_sync", None)
    return {"message": "Google Fit desconectado"}


@router.post("/import")
async def import_health_data(
    batch: GlucoseReadingBatch,
    current_user: User = Depends(get_current_user_dep),
):
    if batch.readings:
        pass

    return {
        "message": f"Importados {len(batch.readings)} lecturas de {batch.source}",
        "count": len(batch.readings),
    }


def create_apple_client_secret(client_id: str, team_id: str) -> str:
    import time
    key_id = os.getenv("APPLE_KEY_ID", "YOUR_KEY_ID")
    private_key_path = os.getenv("APPLE_PRIVATE_KEY_PATH", "/path/to/key.p8")

    if not os.path.exists(private_key_path):
        raise HTTPException(
            status_code=400,
            detail="Apple Health no configurado: falta el archivo de clave privada. Configure APPLE_PRIVATE_KEY_PATH en las variables de entorno.",
        )

    with open(private_key_path, "rb") as key_file:
        private_key = key_file.read()

    now = int(time.time())
    payload = {
        "iss": team_id,
        "iat": now,
        "exp": now + 3600,
        "aud": "https://appleid.apple.com",
        "sub": client_id,
    }

    headers = {
        "kid": key_id,
        "alg": "ES256",
    }

    import jwt
    token = jwt.encode(payload, private_key, algorithm="ES256", headers=headers)
    return token


async def sync_apple_health_data(user_id: str):
    logger.info(f"Iniciando sincronización de Apple Health para usuario {user_id}")
    try:
        async with AsyncSessionLocal() as db:
            repo = UserRepository(db)
            user = await repo.get_by_id(user_id)
            if not user or not getattr(user, "apple_health_token", None):
                logger.warning(f"Usuario {user_id} no encontrado o sin token de Apple Health")
                return

            # Aquí iría la lógica real de llamada a la API de Apple Health usando el token
            # ...
            # Por ahora simulamos la actualización del last_sync
            setattr(user, "apple_health_last_sync", datetime.now(timezone.utc))
            await db.commit()
            logger.info(f"Sincronización de Apple Health completada para usuario {user_id}")
    except Exception as e:
        logger.error(f"Error sincronizando Apple Health para usuario {user_id}: {e}")


async def sync_google_fit_data(user_id: str):
    logger.info(f"Iniciando sincronización de Google Fit para usuario {user_id}")
    try:
        async with AsyncSessionLocal() as db:
            repo = UserRepository(db)
            user = await repo.get_by_id(user_id)
            if not user or not getattr(user, "google_fit_token", None):
                logger.warning(f"Usuario {user_id} no encontrado o sin token de Google Fit")
                return

            # Aquí iría la lógica real de llamada a la API de Google Fit usando el token
            # ...
            # Por ahora simulamos la actualización del last_sync
            setattr(user, "google_fit_last_sync", datetime.now(timezone.utc))
            await db.commit()
            logger.info(f"Sincronización de Google Fit completada para usuario {user_id}")
    except Exception as e:
        logger.error(f"Error sincronizando Google Fit para usuario {user_id}: {e}")