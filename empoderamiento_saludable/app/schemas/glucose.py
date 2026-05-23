from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict


class DiabetesType(str, Enum):
    TYPE_1 = "type_1"
    TYPE_2 = "type_2"
    PREDIABETES = "prediabetes"
    GESTATIONAL = "gestational"
    OTHER = "other"


class GlucoseObservationBase(BaseModel):
    value: float = Field(..., ge=0, le=600, description="Glucose value in mg/dL")
    unit: str = "mg/dL"
    observation_type: str = "capillary"
    meal_context: str | None = None
    loinc_code: str | None = None


class GlucoseObservationCreate(GlucoseObservationBase):
    effective_datetime: datetime


class GlucoseObservationUpdate(BaseModel):
    value: float | None = Field(default=None, ge=0, le=600)
    meal_context: str | None = None


class GlucoseObservationInDB(GlucoseObservationBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    fhir_observation_id: str | None = None
    effective_datetime: datetime
    alert_level: str | None = None
    created_at: datetime


class GlucoseObservationResponse(GlucoseObservationInDB):
    pass


class GlucoseAlert(BaseModel):
    level: str
    value: float
    message: str
    recommendation: str | None = None


class GlucoseHistoryResponse(BaseModel):
    items: list[GlucoseObservationResponse]
    total: int
    cursor: str | None = None