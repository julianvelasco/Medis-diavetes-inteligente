from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserResponse, Token
from app.services.redis_client import store_token, revoke_user_tokens


router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db=Depends(get_db)):
    # Validate password strength
    from app.api.v1.endpoints.security import check_password_strength
    strength_result = await check_password_strength(user_in.password)
    if strength_result["strength"] == "weak":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"La contraseña es muy débil: {', '.join(strength_result['feedback'])}"
        )

    repo = UserRepository(db)
    existing = await repo.get_by_email(user_in.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    hashed = hash_password(user_in.password)
    user = await repo.create(email=user_in.email, hashed_password=hashed, full_name=user_in.full_name)
    await db.commit()
    return user


@router.post("/token", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db=Depends(get_db),
):
    repo = UserRepository(db)
    user = await repo.get_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    access_token, access_jti = create_access_token(data={"sub": user.id, "patient": user.fhir_patient_id})
    refresh_token, refresh_jti = create_refresh_token(data={"sub": user.id})

    await store_token(access_jti, user.id, "access")
    await store_token(refresh_jti, user.id, "refresh")

    try:
        from prometheus_client import Counter
        Counter("auth_tokens_total", "Total authentication tokens issued", ["type"]).labels(type="access").inc()
        Counter("auth_tokens_total", "Total authentication tokens issued", ["type"]).labels(type="refresh").inc()
    except Exception:
        pass

    return Token(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=Token)
async def refresh_token(refresh_token: str, db=Depends(get_db)):
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    jti = payload.get("jti")
    if jti:
        from app.services.redis_client import is_token_revoked
        if await is_token_revoked(jti, "refresh"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked")

    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    if jti:
        await store_token(jti, user_id, "refresh")
    new_access, access_jti = create_access_token(data={"sub": user_id, "patient": user.fhir_patient_id})
    new_refresh, new_refresh_jti = create_refresh_token(data={"sub": user_id})
    await store_token(access_jti, user_id, "access")
    await store_token(new_refresh_jti, user_id, "refresh")
    return Token(access_token=new_access, refresh_token=new_refresh)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


@router.post("/logout")
async def logout(current_user: Annotated[User, Depends(get_current_user)]):
    await revoke_user_tokens(str(current_user.id))
    return {"message": "Logged out successfully"}