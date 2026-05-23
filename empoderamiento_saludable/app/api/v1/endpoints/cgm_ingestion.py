from datetime import datetime, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_active_user
from app.core.logging import get_logger
from app.models.user import User
from app.repositories.glucose_repository import GlucoseRepository
from app.schemas.cgm import CGMBatchUpload, CGMBatchResult, CGMSource
from app.services.fhir.client import FHIRClient
from app.services.fhir.resource_builder import FHIRResourceBuilder
from app.services.fhir.cgm_device_mapper import cgm_device_mapper


router = APIRouter(tags=["CGM Ingestion"])
logger = get_logger(__name__)


@router.post("/upload", response_model=CGMBatchResult, status_code=status.HTTP_201_CREATED)
async def upload_cgm_batch(
    batch: CGMBatchUpload,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if not current_user.fhir_patient_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="FHIR patient not linked. Create a patient first.",
        )

    observations_created = []
    failed = 0
    errors = []

    for i, raw_reading in enumerate(batch.readings):
        try:
            if batch.source in (CGMSource.DEXCOM_G6, CGMSource.DEXCOM_G7):
                parsed = cgm_device_mapper.parse_dexcom_reading(raw_reading)
            else:
                parsed = cgm_device_mapper.parse_libre_reading(raw_reading)

            if not parsed:
                failed += 1
                errors.append(f"Reading {i}: failed to parse")
                continue

            if parsed["value"] < 20 or parsed["value"] > 600:
                failed += 1
                errors.append(f"Reading {i}: value {parsed['value']} out of range")
                continue

            effective_dt = parsed["datetime"]
            if isinstance(effective_dt, str):
                effective_dt = datetime.fromisoformat(effective_dt.replace("Z", "+00:00"))
            if effective_dt.tzinfo is None:
                effective_dt = effective_dt.replace(tzinfo=timezone.utc)

            fhir_obs = FHIRResourceBuilder.build_observation(
                patient_id=current_user.fhir_patient_id,
                value=parsed["value"],
                effective_datetime=effective_dt.isoformat(),
                loinc_code="14743-9",
                status="final",
                category="laboratory",
            )

            client = FHIRClient(auth_token=None)
            created = await client.create("Observation", fhir_obs)
            await client.close()

            if created:
                repo = GlucoseRepository(db)
                local = await repo.create(
                    user_id=current_user.id,
                    value=parsed["value"],
                    effective_datetime=effective_dt,
                    observation_type="cgm",
                    loinc_code="14743-9",
                )
                local.fhir_observation_id = created["id"]
                observations_created.append(created["id"])
            else:
                failed += 1
                errors.append(f"Reading {i}: FHIR sync failed")

        except Exception as e:
            failed += 1
            errors.append(f"Reading {i}: {str(e)}")

    await db.commit()

    logger.info(
        "cgm_batch_uploaded",
        user_id=current_user.id,
        total=len(batch.readings),
        successful=len(observations_created),
        failed=failed,
    )

    return CGMBatchResult(
        processed=len(batch.readings),
        successful=len(observations_created),
        failed=failed,
        observations_created=observations_created,
        errors=errors[:20],
    )


@router.post("/device/register/{device_id}/{source}", status_code=status.HTTP_201_CREATED)
async def register_cgm_device(
    device_id: Annotated[str, Path(description="Device identifier")],
    source: Annotated[CGMSource, Path(description="CGM source (dexcom_g6, dexcom_g7, freestyle_libre_1, freestyle_libre_2, freestyle_libre_3, medtronic_guardian)")],
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    if not current_user.fhir_patient_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="FHIR patient not linked",
        )

    device_resource = cgm_device_mapper.build_device_resource(device_id, source.value)

    client = FHIRClient(auth_token=None)
    created = await client.create("Device", device_resource)
    await client.close()

    if not created:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to register device on FHIR server",
        )

    usage = cgm_device_mapper.build_device_use_statement(
        device_id=device_id,
        device_uuid=created["id"],
        patient_id=current_user.fhir_patient_id,
        start_date=datetime.now(timezone.utc),
        source=source.value,
    )

    client2 = FHIRClient(auth_token=None)
    usage_created = await client2.create("DeviceUsage", usage)
    await client2.close()

    logger.info(
        "cgm_device_registered",
        user_id=current_user.id,
        device_id=device_id,
        source=source.value,
        fhir_device_id=created["id"],
    )

    return {
        "device": created,
        "usage_statement": usage_created,
        "device_id": device_id,
        "source": source.value,
    }


@router.get("/devices")
async def list_cgm_devices(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    if not current_user.fhir_patient_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="FHIR patient not linked",
        )

    client = FHIRClient(auth_token=None)
    result = await client.search(
        "DeviceUsage",
        {"patient": current_user.fhir_patient_id},
    )
    await client.close()

    if not result or "entry" not in result:
        return {"devices": []}

    devices = []
    for entry in result["entry"]:
        resource = entry["resource"]
        devices.append({
            "id": resource["id"],
            "status": resource.get("status"),
            "device_reference": resource.get("device", {}).get("reference", {}).get("reference") or resource.get("device", {}).get("concept", {}).get("text"),
            "start_date": resource.get("timingPeriod", {}).get("start"),
            "note": resource.get("note", [{}])[0].get("text") if resource.get("note") else None,
        })

    return {"devices": devices}