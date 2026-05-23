from datetime import datetime
from typing import Annotated, Any
from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_active_user
from app.models.user import User
from app.repositories.glucose_repository import GlucoseRepository
from app.services.fhir.client import FHIRClient
from app.services.fhir.resource_builder import FHIRResourceBuilder
from app.core.logging import get_logger


router = APIRouter(tags=["FHIR Observations"])
logger = get_logger(__name__)


class FHIRObservationCreate(BaseModel):
    patient_id: str
    value: float = Field(..., ge=0, le=600)
    unit: str = "mg/dL"
    effective_datetime: datetime
    loinc_code: str = "2339-0"
    status: str = "final"
    category: str = "laboratory"
    meal_context: str | None = None


class FHIRObservationResponse(BaseModel):
    resource: dict
    local_id: str | None = None


@router.post("/Observation", response_model=FHIRObservationResponse, status_code=status.HTTP_201_CREATED)
async def create_observation(
    obs_in: FHIRObservationCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    sync_to_fhir: bool = Query(default=True),
):
    if sync_to_fhir:
        fhir_obs = FHIRResourceBuilder.build_observation(
            patient_id=obs_in.patient_id,
            value=obs_in.value,
            unit=obs_in.unit,
            effective_datetime=obs_in.effective_datetime.isoformat(),
            loinc_code=obs_in.loinc_code,
            status=obs_in.status,
            category=obs_in.category,
            meal_context=obs_in.meal_context,
        )

        client = FHIRClient(auth_token=None)
        created = await client.create("Observation", fhir_obs)
        await client.close()

        if created:
            repo = GlucoseRepository(db)
            local = await repo.create(
                user_id=current_user.id,
                value=obs_in.value,
                effective_datetime=obs_in.effective_datetime,
                observation_type=obs_in.category,
                meal_context=obs_in.meal_context,
                loinc_code=obs_in.loinc_code,
            )
            local.fhir_observation_id = created["id"]
            await db.commit()
            logger.info("fhir_observation_created", fhir_id=created["id"], local_id=local.id)
            return FHIRObservationResponse(resource=created, local_id=local.id)

    repo = GlucoseRepository(db)
    local = await repo.create(
        user_id=current_user.id,
        value=obs_in.value,
        effective_datetime=obs_in.effective_datetime,
        observation_type=obs_in.category,
        meal_context=obs_in.meal_context,
        loinc_code=obs_in.loinc_code,
    )
    await db.commit()

    return FHIRObservationResponse(resource={"local_only": True, "id": local.id}, local_id=local.id)


@router.get("/Observation/{observation_id}")
async def read_observation(
    observation_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    client = FHIRClient(auth_token=None)
    obs = await client.read("Observation", observation_id)
    await client.close()

    if not obs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Observation not found",
        )
    return obs


@router.get("/Observation")
async def search_observations(
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient: str | None = Query(default=None),
    code: str | None = Query(default=None, description="LOINC code"),
    category: str | None = Query(default=None),
    _count: int = Query(default=100, ge=1, le=500),
    _since: datetime | None = Query(default=None),
):
    params: dict[str, Any] = {"_count": _count}
    if patient:
        params["patient"] = patient
    if code:
        params["code"] = f"http://loinc.org|{code}"
    if category:
        params["category"] = category
    if _since:
        params["_since"] = _since.isoformat()

    client = FHIRClient(auth_token=None)
    result = await client.search("Observation", params)
    await client.close()

    if not result:
        return {"resourceType": "Bundle", "type": "searchset", "total": 0, "entry": []}

    return result


@router.put("/Observation/{observation_id}")
async def update_observation(
    observation_id: str,
    obs_in: FHIRObservationCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    fhir_obs = FHIRResourceBuilder.build_observation(
        id=observation_id,
        patient_id=obs_in.patient_id,
        value=obs_in.value,
        unit=obs_in.unit,
        effective_datetime=obs_in.effective_datetime.isoformat(),
        loinc_code=obs_in.loinc_code,
        status=obs_in.status,
        category=obs_in.category,
        meal_context=obs_in.meal_context,
    )

    client = FHIRClient(auth_token=None)
    updated = await client.update("Observation", observation_id, fhir_obs)
    await client.close()

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to update observation on FHIR server",
        )

    return updated


@router.delete("/Observation/{observation_id}")
async def delete_observation(
    observation_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    client = FHIRClient(auth_token=None)
    success = await client.delete("Observation", observation_id)
    await client.close()

    if not success:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to delete observation on FHIR server",
        )

    return {"outcome": "deleted", "resourceType": "Observation", "id": observation_id}