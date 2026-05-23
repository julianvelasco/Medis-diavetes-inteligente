from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserBase(BaseModel):
    email: EmailStr
    full_name: str | None = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = None
    password: str | None = Field(default=None, min_length=8)


class UserInDB(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    fhir_patient_id: str | None = None
    is_active: bool = True
    is_superuser: bool = False
    created_at: datetime


class UserResponse(UserInDB):
    pass


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str | None = None
    exp: datetime | None = None
    type: str | None = None


class AuthRequest(BaseModel):
    email: EmailStr
    password: str