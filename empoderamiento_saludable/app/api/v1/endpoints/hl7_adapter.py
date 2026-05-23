from datetime import datetime, timezone
from typing import Annotated, Any
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_active_user
from app.core.logging import get_logger
from app.models.user import User
from app.services.fhir.client import FHIRClient
from app.services.fhir.hl7_adapter import hl7_converter


router = APIRouter(tags=["HL7 v2 → FHIR"])
logger = get_logger(__name__)


class HL7ConversionRequest(BaseModel):
    hl7_message: str


class HL7ConversionResponse(BaseModel):
    patient: dict | None = None
    observations: list[dict] = []
    observation_count: int
    sync_to_fhir: bool = True


@router.post("/convert", response_model=HL7ConversionResponse)
async def convert_hl7_message(
    request: HL7ConversionRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    sync_to_fhir: bool = True,
):
    if not current_user.fhir_patient_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="FHIR patient not linked. Create a patient first.",
        )

    try:
        result = hl7_converter.convert_message(
            request.hl7_message,
            current_user.fhir_patient_id,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to parse HL7 message: {str(e)}",
        )

    created_observations = []
    if sync_to_fhir and result["observations"]:
        client = FHIRClient(auth_token=None)
        for obs in result["observations"]:
            created = await client.create("Observation", obs)
            if created:
                created_observations.append(created["id"])
        await client.close()

        if created_observations:
            from app.repositories.glucose_repository import GlucoseRepository
            repo = GlucoseRepository(db)
            for obs in result["observations"]:
                try:
                    value = obs.get("valueQuantity", {}).get("value", 0)
                    dt_str = obs.get("effectiveDateTime")
                    if dt_str:
                        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00")) 
                    else:
                        dt = datetime.now(timezone.utc)

                    await repo.create(
                        user_id=current_user.id,
                        value=float(value),
                        effective_datetime=dt,
                        observation_type="laboratory",
                    )
                except Exception as e:
                    logger.warning("hl7_local_store_failed", error=str(e))
            await db.commit()

    logger.info(
        "hl7_conversion",
        user_id=current_user.id,
        obs_count=len(result["observations"]),
        synced=len(created_observations),
    )

    return HL7ConversionResponse(
        patient=result["patient"],
        observations=result["observations"],
        observation_count=len(result["observations"]),
        sync_to_fhir=sync_to_fhir,
    )


@router.post("/convert/batch")
async def convert_hl7_batch(
    messages: list[str],
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if not current_user.fhir_patient_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="FHIR patient not linked",
        )

    total_observations = 0
    total_patients = 0
    errors = []

    for i, hl7_text in enumerate(messages):
        try:
            result = hl7_converter.convert_message(hl7_text, current_user.fhir_patient_id)
            total_observations += len(result["observations"])
            if result["patient"]:
                total_patients += 1
        except Exception as e:
            errors.append(f"Message {i}: {str(e)}")

    return {
        "processed": len(messages),
        "total_observations": total_observations,
        "patients": total_patients,
        "errors": errors[:10],
    }