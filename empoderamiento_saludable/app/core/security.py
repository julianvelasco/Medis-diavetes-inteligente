from __future__ import annotations
import base64
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, TYPE_CHECKING

from jose import jwt, JWTError
from passlib.context import CryptContext
from cryptography.fernet import Fernet

from app.core.config import settings

if TYPE_CHECKING:
    from app.models.user import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

_fernet: Fernet | None = None


def get_fernet() -> Fernet:
    """
    Construye el objeto Fernet usando la clave de cifrado del config.
    La clave se normaliza a exactamente 32 bytes antes de codificarla en base64.
    """
    global _fernet
    if _fernet is None:
        # Usar encryption_key_bytes del config (ya normalizado a 32 bytes)
        key = base64.urlsafe_b64encode(settings.encryption_key_bytes)
        _fernet = Fernet(key)
    return _fernet


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> tuple[str, str]:
    jti = str(uuid.uuid4())
    to_encode = data.copy()
    to_encode["jti"] = jti
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc), "type": "access"})
    return jwt.encode(to_encode, settings.secret_key, algorithm="HS256"), jti


def create_refresh_token(data: dict[str, Any]) -> tuple[str, str]:
    jti = str(uuid.uuid4())
    to_encode = data.copy()
    to_encode["jti"] = jti
    expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc), "type": "refresh"})
    return jwt.encode(to_encode, settings.secret_key, algorithm="HS256"), jti


def decode_token(token: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return payload
    except JWTError:
        return None


def encrypt_field(value: str) -> str:
    return get_fernet().encrypt(value.encode()).decode()


def decrypt_field(encrypted: str) -> str:
    return get_fernet().decrypt(encrypted.encode()).decode()


async def get_current_user_from_token(token: str) -> "User":
    payload = decode_token(token)
    if payload is None:
        raise ValueError("Invalid token")

    user_id: str | None = payload.get("sub")
    if user_id is None:
        raise ValueError("Invalid token payload")

    from app.repositories.user_repository import UserRepository
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        repo = UserRepository(session)
        user = await repo.get_by_id(user_id)
        if user is None:
            raise ValueError("User not found")
        return user