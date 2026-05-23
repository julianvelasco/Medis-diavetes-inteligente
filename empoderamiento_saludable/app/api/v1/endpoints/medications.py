from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.deps import get_db, get_current_active_user
from app.models.user import User
from app.models.medication import Medication


router = APIRouter(prefix="/medications", tags=["medications"])


class MedicationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    dosage: str | None = Field(default=None, max_length=100)
    frequency: str | None = Field(default=None, max_length=100)
    code: str | None = Field(default=None, max_length=50, description="RxNorm code")
    is_insulin: bool = False


class MedicationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    dosage: str | None = Field(default=None, max_length=100)
    frequency: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None
    is_insulin: bool | None = None


class MedicationResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    name: str
    dosage: str | None
    frequency: str | None
    code: str | None
    is_active: bool
    is_insulin: bool
    created_at: datetime
    updated_at: datetime


class MedicationListResponse(BaseModel):
    data: list[MedicationResponse]
    total: int


@router.get("/", response_model=MedicationListResponse)
async def list_medications(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    active_only: bool = True,
):
    query = select(Medication).where(Medication.user_id == current_user.id)
    if active_only:
        query = query.where(Medication.is_active == True)
    query = query.order_by(Medication.created_at.desc())

    result = await db.execute(query)
    meds = result.scalars().all()

    return MedicationListResponse(
        data=[MedicationResponse.model_validate(m) for m in meds],
        total=len(meds),
    )


@router.post("/", response_model=MedicationResponse, status_code=status.HTTP_201_CREATED)
async def create_medication(
    body: MedicationCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    med = Medication(
        user_id=current_user.id,
        name=body.name,
        dosage=body.dosage,
        frequency=body.frequency,
        code=body.code,
        is_insulin=body.is_insulin,
        is_active=True,
    )
    db.add(med)
    await db.commit()
    await db.refresh(med)
    return med


@router.get("/{medication_id}", response_model=MedicationResponse)
async def get_medication(
    medication_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    med = await db.get(Medication, medication_id)
    if not med or med.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )
    return med


@router.patch("/{medication_id}", response_model=MedicationResponse)
async def update_medication(
    medication_id: str,
    body: MedicationUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    med = await db.get(Medication, medication_id)
    if not med or med.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )

    if body.name is not None:
        med.name = body.name
    if body.dosage is not None:
        med.dosage = body.dosage
    if body.frequency is not None:
        med.frequency = body.frequency
    if body.is_active is not None:
        med.is_active = body.is_active
    if body.is_insulin is not None:
        med.is_insulin = body.is_insulin

    med.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(med)
    return med


@router.delete("/{medication_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_medication(
    medication_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    med = await db.get(Medication, medication_id)
    if not med or med.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found",
        )
    # Soft delete — marcar como inactivo en lugar de borrar
    med.is_active = False
    med.updated_at = datetime.now(timezone.utc)
    await db.commit()
