from datetime import datetime
from typing import Annotated, Any
from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_active_user
from app.models.user import User
from app.services.fhir.client import FHIRClient
from app.services.fhir.resource_builder import FHIRResourceBuilder
from app.core.logging import get_logger


router = APIRouter(tags=["FHIR Patient"])
logger = get_logger(__name__)


class FHIRPatientCreate(BaseModel):
    identifier: str | None = None
    family_name: str | None = None
    given_name: str | None = None
    birth_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    gender: str = "unknown"
    diabetes_type: str | None = None


class FHIRPatientResponse(BaseModel):
    resource: dict
    internal_id: str | None = None
    linked: bool = False


@router.post("/Patient", response_model=FHIRPatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(
    patient_in: FHIRPatientCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    sync_to_fhir: bool = Query(default=True),
):
    fhir_patient = FHIRResourceBuilder.build_patient(
        identifier_value=patient_in.identifier,
        family_name=patient_in.family_name,
        given_name=patient_in.given_name,
        birth_date=patient_in.birth_date,
        gender=patient_in.gender,
        diabetes_type=patient_in.diabetes_type,
    )

    if sync_to_fhir:
        client = FHIRClient(auth_token=None)
        created = await client.create("Patient", fhir_patient)
        await client.close()

        if created:
            from app.repositories.user_repository import UserRepository
            repo = UserRepository(db)
            await repo.update_fhir_patient_id(current_user.id, created["id"])
            await db.commit()
            logger.info("fhir_patient_created", fhir_id=created["id"], user_id=current_user.id)
            return FHIRPatientResponse(
                resource=created,
                internal_id=current_user.id,
                linked=True,
            )

    return FHIRPatientResponse(resource=fhir_patient, internal_id=current_user.id, linked=False)


@router.get("/Patient/{patient_id}")
async def read_patient(
    patient_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    client = FHIRClient(auth_token=None)
    patient = await client.read("Patient", patient_id)
    await client.close()

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found",
        )

    return patient


@router.get("/Patient/{patient_id}/")
async def patient_everything(
    patient_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    _type: str | None = Query(default=None, description="Comma-separated resource types"),
    since: datetime | None = Query(default=None),
):
    client = FHIRClient(auth_token=None)

    types_to_fetch = (_type or "Observation,MedicationRequest,CarePlan,DiagnosticReport,AllergyIntolerance").split(",")

    resources = []
    for resource_type in types_to_fetch:
        params: dict[str, Any] = {"patient": patient_id, "_count": 100}
        if since:
            params["_since"] = since.isoformat()

        result = await client.search(resource_type.strip(), params)
        if result and "entry" in result:
            for entry in result["entry"]:
                resources.append(entry.get("resource"))

    bundle = {
        "resourceType": "Bundle",
        "type": "searchset",
        "total": len(resources),
        "entry": [{"resource": r} for r in resources],
    }

    await client.close()
    return bundle


@router.put("/Patient/{patient_id}")
async def update_patient(
    patient_id: str,
    patient_update: FHIRPatientCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    fhir_patient = FHIRResourceBuilder.build_patient(
        id=patient_id,
        identifier_value=patient_update.identifier,
        family_name=patient_update.family_name,
        given_name=patient_update.given_name,
        birth_date=patient_update.birth_date,
        gender=patient_update.gender,
        diabetes_type=patient_update.diabetes_type,
    )

    client = FHIRClient(auth_token=None)
    updated = await client.update("Patient", patient_id, fhir_patient)
    await client.close()

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to update patient on FHIR server",
        )

    return updated


@router.delete("/Patient/{patient_id}")
async def delete_patient(
    patient_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    client = FHIRClient(auth_token=None)
    # Asumiendo que FHIRClient implementa un método delete, 
    # de lo contrario, centralizar la lógica de httpx dentro del cliente.
    success = await client.delete("Patient", patient_id)
    await client.close()

    if not success:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to delete patient on FHIR server",
        )

    return {"outcome": "deleted", "resourceType": "Patient", "id": patient_id}
