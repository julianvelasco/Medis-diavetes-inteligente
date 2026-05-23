from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ConsentCreate(BaseModel):
    consent_type: str = Field(..., description="habeas_data, treatment_data, third_party_sharing, marketing")
    version: str = Field(..., description="Versión de la política")
    policy_url: str | None = None


class ConsentGrant(BaseModel):
    granted: bool = Field(..., description="True para aceptar, False para rechazar")
    consent_type: str = Field(..., description="Tipo de consentimiento")
    version: str = Field(..., description="Versión de la política aceptada")
    ip_address: str | None = None
    user_agent: str | None = None
    policy_url: str | None = None
    consent_text: str | None = None
    expires_at: datetime | None = None


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    consent_type: str
    status: str
    version: str
    granted_at: datetime | None
    revoked_at: datetime | None
    expires_at: datetime | None
    is_valid: bool


class ConsentListResponse(BaseModel):
    consents: list[ConsentResponse]
    has_habeas_data: bool


class RevokeConsentRequest(BaseModel):
    consent_type: str


class AuditLogEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    action: str
    resource_type: str | None
    resource_id: str | None
    ip_address: str | None
    created_at: datetime
    response_status: int | None


class HabeasDataPolicy(BaseModel):
    version: str = "1.0"
    title: str = "Política de Tratamiento de Datos Personales"
    law: str = "Ley 1581 de 2012 (Colombia)"
    responsible: str = "Empoderamiento Saludable"
    purpose: str = "Gestión de datos de salud para autocuidado de diabetes"
    data_types: list[str] = [
        "Datos de identificación (nombre, email, fecha nacimiento)",
        "Datos de salud (glucosa, medicación, tipo diabetes)",
        "Datos de dispositivos (CGM, glucómetros)",
    ]
    rights: list[str] = [
        "Conocer, actualizar y rectificar datos personales",
        "Solicitar prueba de autorización",
        "Revocar consentimiento en cualquier momento",
        "Presentar quejas ante la SIC",
    ]
    contact_email: str = "privacidad@empoderamientosaludable.com"
    updated_at: str = "2026-01-01"