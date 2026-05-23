from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime, timezone
import pyotp
import qrcode
import io
import base64
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(tags=["2FA"])


class TotpVerify(BaseModel):
    code: str = Field(..., min_length=6, max_length=6)


class TotpSetupResponse(BaseModel):
    secret: str
    provisioning_uri: str
    qr_code_base64: str


async def get_current_user_dep(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


@router.get("/status")
async def get_2fa_status(
    current_user: User = Depends(get_current_user_dep),
):
    has_totp = getattr(current_user, "totp_secret", None) is not None
    return {
        "totp_enabled": has_totp,
        "backup_codes_count": getattr(current_user, "backup_codes_count", 0),
    }


@router.post("/totp/setup", response_model=TotpSetupResponse)
async def setup_totp(
    current_user: User = Depends(get_current_user_dep),
):
    if getattr(current_user, "totp_secret", None) is not None:
        raise HTTPException(status_code=400, detail="2FA ya esta habilitado")

    email = getattr(current_user, "email", "user@empoderamiento.com")
    secret = pyotp.random_base32()

    totp = pyotp.TOTP(secret)
    provisioning_uri = totp.provisioning_uri(name=email, issuer_name="Empoderamiento Saludable")

    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(provisioning_uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()

    setattr(current_user, "totp_secret", secret)
    setattr(current_user, "totp_pending_setup", True)

    return TotpSetupResponse(
        secret=secret,
        provisioning_uri=provisioning_uri,
        qr_code_base64=f"data:image/png;base64,{qr_code_base64}",
    )


@router.post("/totp/verify")
async def verify_totp_setup(
    code: TotpVerify,
    current_user: User = Depends(get_current_user_dep),
):
    secret = getattr(current_user, "totp_secret", None)
    if secret is None:
        raise HTTPException(status_code=400, detail="2FA no esta configurado")

    totp = pyotp.TOTP(secret)
    if not totp.verify(code.code):
        raise HTTPException(status_code=400, detail="Codigo invalido")

    pending_setup = getattr(current_user, "totp_pending_setup", False)
    if pending_setup:
        backup_codes = generate_backup_codes()
        setattr(current_user, "totp_pending_setup", False)
        setattr(current_user, "backup_codes", backup_codes)
        setattr(current_user, "backup_codes_count", len(backup_codes))

    return {"message": "2FA habilitado exitosamente", "backup_codes": backup_codes if pending_setup else []}


@router.post("/totp/disable")
async def disable_totp(
    code: TotpVerify,
    current_user: User = Depends(get_current_user_dep),
):
    secret = getattr(current_user, "totp_secret", None)
    if secret is None:
        raise HTTPException(status_code=400, detail="2FA no esta habilitado")

    totp = pyotp.TOTP(secret)
    if not totp.verify(code.code):
        raise HTTPException(status_code=400, detail="Codigo invalido")

    setattr(current_user, "totp_secret", None)
    setattr(current_user, "backup_codes", None)
    setattr(current_user, "backup_codes_count", 0)

    return {"message": "2FA deshabilitado"}


@router.post("/totp/validate")
async def validate_totp(
    code: TotpVerify,
    current_user: User = Depends(get_current_user_dep),
):
    secret = getattr(current_user, "totp_secret", None)
    if secret is None:
        raise HTTPException(status_code=400, detail="2FA no esta configurado")

    totp = pyotp.TOTP(secret)
    if not totp.verify(code.code):
        raise HTTPException(status_code=400, detail="Codigo invalido")

    return {"valid": True, "message": "Codigo validado"}


@router.post("/backup-codes/regenerate")
async def regenerate_backup_codes(
    code: TotpVerify,
    current_user: User = Depends(get_current_user_dep),
):
    secret = getattr(current_user, "totp_secret", None)
    if secret is None:
        raise HTTPException(status_code=400, detail="2FA no esta habilitado")

    totp = pyotp.TOTP(secret)
    if not totp.verify(code.code):
        raise HTTPException(status_code=400, detail="Codigo invalido")

    backup_codes = generate_backup_codes()
    setattr(current_user, "backup_codes", backup_codes)
    setattr(current_user, "backup_codes_count", len(backup_codes))

    return {"backup_codes": backup_codes}


def generate_backup_codes(count: int = 8) -> list[str]:
    import secrets
    codes = []
    for _ in range(count):
        code = "-".join([
            secrets.token_hex(4),
            secrets.token_hex(4),
        ])
        codes.append(code.upper())
    return codes