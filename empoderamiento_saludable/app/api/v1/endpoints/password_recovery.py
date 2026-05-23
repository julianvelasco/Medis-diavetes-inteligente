from datetime import datetime, timezone, timedelta
import secrets
import hashlib

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.repositories.user_repository import UserRepository


router = APIRouter()

_reset_tokens: dict[str, dict] = {}


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)


class OTPRequest(BaseModel):
    email: EmailStr


class OTPVerifyRequest(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6)


class OTPResponse(BaseModel):
    message: str
    expires_in: int = 900


_otp_codes: dict[str, dict] = {}


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/forgot-password")
async def forgot_password(body: ForgotPasswordRequest, db=Depends(get_db)):
    repo = UserRepository(db)
    user = await repo.get_by_email(body.email)

    token = secrets.token_urlsafe(32)
    token_hash = _hash_token(token)
    expires = datetime.now(timezone.utc) + timedelta(minutes=15)

    _reset_tokens[token_hash] = {
        "email": body.email,
        "expires": expires,
    }

    print(f"[PASSWORD RESET] Token para {body.email}: {token[:16]}... (expira en 15 min)")

    return {
        "message": "Si el correo existe, se envió un enlace de recuperación.",
        "expires_in": 900,
    }


@router.post("/reset-password")
async def reset_password(body: ResetPasswordRequest):
    token_hash = _hash_token(body.token)

    token_data = _reset_tokens.get(token_hash)
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token inválido o expirado",
        )

    if datetime.now(timezone.utc) > token_data["expires"]:
        del _reset_tokens[token_hash]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token expirado. Solicita uno nuevo.",
        )

    from app.core.security import hash_password
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        repo = UserRepository(session)
        user = await repo.get_by_email(token_data["email"])
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")

        user.hashed_password = hash_password(body.new_password)
        await session.commit()

    del _reset_tokens[token_hash]

    return {"message": "Contraseña actualizada exitosamente"}


@router.post("/change-password")
async def change_password(
    body: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db),
):
    from app.core.security import hash_password, verify_password

    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Contraseña actual incorrecta",
        )

    current_user.hashed_password = hash_password(body.new_password)
    await db.commit()

    return {"message": "Contraseña cambiada exitosamente"}


@router.post("/request-otp", response_model=OTPResponse)
async def request_otp(body: OTPRequest):
    code = "".join(str(secrets.randbelow(10)) for _ in range(6))
    expires = datetime.now(timezone.utc) + timedelta(minutes=15)

    _otp_codes[body.email] = {
        "code": code,
        "expires": expires,
        "attempts": 0,
    }

    print(f"[OTP] Código para {body.email}: {code} (expira en 15 min)")

    return OTPResponse(
        message=f"Código de verificación enviado a {body.email}",
        expires_in=900,
    )


@router.post("/verify-otp")
async def verify_otp(body: OTPVerifyRequest):
    otp_data = _otp_codes.get(body.email)

    if not otp_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Código no solicitado o expirado",
        )

    if datetime.now(timezone.utc) > otp_data["expires"]:
        del _otp_codes[body.email]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Código expirado. Solicita uno nuevo.",
        )

    if otp_data["attempts"] >= 3:
        del _otp_codes[body.email]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Demasiados intentos. Solicita un nuevo código.",
        )

    if body.code != otp_data["code"]:
        otp_data["attempts"] += 1
        remaining = 3 - otp_data["attempts"]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Código incorrecto. Intenta de nuevo ({remaining} intentos restantes)",
        )

    del _otp_codes[body.email]
    return {"message": "Código verificado exitosamente", "verified": True}


@router.post("/resend-otp", response_model=OTPResponse)
async def resend_otp(body: OTPRequest):
    return await request_otp(body)