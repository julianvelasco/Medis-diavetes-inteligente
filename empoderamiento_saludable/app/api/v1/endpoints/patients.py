from datetime import date, datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from fhir.resources.bundle import Bundle, BundleEntry, BundleLink

from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.models.patient import Patient as PatientModel
from app.services.fhir.converters import FHIRConverter


router = APIRouter(prefix="/patients", tags=["patients"])


class PatientCreate(BaseModel):
    family_name: str | None = None
    given_name: str | None = None
    birth_date: str | None = None
    gender: str | None = "unknown"
    diabetes_type: str | None = None
    identifier: str | None = None


class PatientUpdate(BaseModel):
    family_name: str | None = None
    given_name: str | None = None
    birth_date: str | None = None
    gender: str | None = None
    diabetes_type: str | None = None


class PatientResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    family_name: str | None = None
    given_name: str | None = None
    birth_date: date | None = None
    gender: str | None = None
    diabetes_type: str | None = None
    identifier_value: str | None = None
    created_at: datetime
    updated_at: datetime


@router.post("/", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(
    body: PatientCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if body.identifier is not None:
        existing = await db.execute(select(PatientModel).where(PatientModel.identifier_value == body.identifier))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Patient with this identifier already exists")

    try:
        parsed_birth_date = date.fromisoformat(body.birth_date) if body.birth_date else None
    except (ValueError, TypeError):
        parsed_birth_date = None

    patient = PatientModel(
        id=current_user.id,
        identifier_value=body.identifier,
        family_name=body.family_name,
        given_name=body.given_name,
        birth_date=parsed_birth_date,
        gender=body.gender,
        diabetes_type=body.diabetes_type,
    )
    db.add(patient)
    await db.commit()
    await db.refresh(patient)
    return patient


@router.get("/me", response_model=PatientResponse)
async def get_my_patient(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    patient = await db.get(PatientModel, current_user.id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    return patient


@router.patch("/me", response_model=PatientResponse)
async def update_my_patient(
    body: PatientUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    patient = await db.get(PatientModel, current_user.id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    if body.family_name is not None:
        patient.family_name = body.family_name
    if body.given_name is not None:
        patient.given_name = body.given_name
    if body.birth_date is not None:
        try:
            patient.birth_date = date.fromisoformat(body.birth_date)
        except (ValueError, TypeError):
            patient.birth_date = None
    if body.gender is not None:
        patient.gender = body.gender
    if body.diabetes_type is not None:
        patient.diabetes_type = body.diabetes_type

    patient.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(patient)
    return patient


@router.get("/export/fhir", response_model=Dict[str, Any])
async def export_patients_bundle(
    request: Request,
    db: AsyncSession = Depends(get_db),
    offset: int = Query(0, ge=0, description="Número de registros a saltar"),
    limit: int = Query(50, ge=1, le=500, description="Cantidad de registros por página"),
    family: str | None = Query(None, description="Filtrar por apellido (búsqueda parcial)"),
    gender: str | None = Query(None, description="Filtrar por género (male, female, other, unknown)"),
) -> Dict[str, Any]:
    try:
        filters = []
        if family:
            filters.append(PatientModel.family_name.ilike(f"%{family}%"))
        if gender:
            filters.append(PatientModel.gender == gender)

        count_query = select(func.count()).select_from(PatientModel).where(*filters)
        count_result = await db.execute(count_query)
        total_count = count_result.scalar() or 0

        query = select(PatientModel).where(*filters).offset(offset).limit(limit)
        result = await db.execute(query)
        db_patients = result.scalars().all()

        entries = []
        for db_p in db_patients:
            fhir_p = FHIRConverter.to_fhir_patient(db_p)
            entry = BundleEntry(fullUrl=f"Patient/{db_p.id}", resource=fhir_p)
            entries.append(entry)

        links = [BundleLink(relation="self", url=str(request.url))]

        if offset + limit < total_count:
            next_url = str(request.url.include_query_params(offset=offset + limit, limit=limit))
            links.append(BundleLink(relation="next", url=next_url))

        if offset > 0:
            prev_url = str(request.url.include_query_params(offset=max(0, offset - limit), limit=limit))
            links.append(BundleLink(relation="previous", url=prev_url))

        bundle = Bundle(type="searchset", total=total_count, link=links, entry=entries)
        return bundle.model_dump(exclude_none=True) if hasattr(bundle, "model_dump") else bundle.dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al exportar bundle: {str(e)}")