from fastapi import APIRouter

from app.api.v1.endpoints import auth, patients, observations, ai_insights, ml_predictions, fhir_patients, fhir_observations, cgm_ingestion, hl7_adapter, consent, notifications, websocket, health_integrations, two_factor, security, password_recovery, glucose_goals, medications
from app.services.fhir.smart_backend import router as smart_router

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(password_recovery.router, prefix="/auth", tags=["Password Recovery"])
api_router.include_router(patients.router, tags=["patients"])
api_router.include_router(observations.router, prefix="/observations", tags=["observations"])
api_router.include_router(glucose_goals.router, tags=["Glucose Goals"])
api_router.include_router(medications.router, tags=["medications"])
api_router.include_router(ai_insights.router, prefix="/ai", tags=["ai"])
api_router.include_router(ml_predictions.router, prefix="/ml", tags=["ml"])
api_router.include_router(fhir_patients.router, prefix="/fhir", tags=["FHIR Patient"])
api_router.include_router(fhir_observations.router, prefix="/fhir", tags=["FHIR Observation"])
api_router.include_router(cgm_ingestion.router, prefix="/cgm", tags=["CGM Ingestion"])
api_router.include_router(hl7_adapter.router, prefix="/hl7", tags=["HL7 v2 Adapter"])
api_router.include_router(consent.router, prefix="/consent", tags=["Consentimiento"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(websocket.router, prefix="/ws", tags=["WebSocket"])
api_router.include_router(health_integrations.router, prefix="/health-integrations", tags=["Health Integrations"])
api_router.include_router(two_factor.router, prefix="/auth/2fa", tags=["2FA"])
api_router.include_router(security.router, prefix="/security", tags=["Security"])
api_router.include_router(smart_router, tags=["SMART on FHIR"])