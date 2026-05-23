from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class CGMSource(str, Enum):
    DEXCOM_G6 = "dexcom_g6"
    DEXCOM_G7 = "dexcom_g7"
    FREESTYLE_LIBRE_1 = "freestyle_libre_1"
    FREESTYLE_LIBRE_2 = "freestyle_libre_2"
    FREESTYLE_LIBRE_3 = "freestyle_libre_3"
    MEDTRONIC_GUARDIAN = "medtronic_guardian"
    GENERIC_CGM = "generic_cgm"


class DexcomReading(BaseModel):
    system_time: datetime
    display_time: datetime
    glucose_value: float
    glucose_trend: str | None = None
    glucose_trend_direction: str | None = None
    signal_strength: int | None = None
    battery_level: int | None = None
    is_computed: bool = False


class LibreReading(BaseModel):
    timestamp: datetime
    glucose_value: float
    glucose_flag: str | None = None
    scan_timestamp: datetime | None = None
    isig: float | None = None


class CGMBatchUpload(BaseModel):
    source: CGMSource
    device_id: str
    readings: list[dict[str, Any]] = Field(..., min_length=1, max_length=2880)
    timezone: str = "UTC"


class CGMBatchResult(BaseModel):
    processed: int
    successful: int
    failed: int
    observations_created: list[str]
    device_use_statement_id: str | None = None
    errors: list[str] = []