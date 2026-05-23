from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Query, Depends, status
from fastapi.responses import RedirectResponse

from app.core.config import settings
from app.core.logging import get_logger


logger = get_logger(__name__)

router = APIRouter(prefix="/smart", tags=["SMART on FHIR"])


class SMARTBackend:
    def __init__(self):
        self.auth_url = settings.fhir_auth_server_url
        self.token_url = f"{self.auth_url}/token"
        self.register_url = f"{self.auth_url}/register"

    def get_authorization_url(
        self,
        client_id: str,
        redirect_uri: str,
        scope: str = "patient/*.read",
        state: str | None = None,
        aud: str | None = None,
        launch: str | None = None,
    ) -> str:
        params: dict[str, str] = {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "scope": scope,
            "state": state or "",
        }
        if aud:
            params["aud"] = aud
        if launch:
            params["launch"] = launch

        return f"{self.auth_url}/authorize?{urlencode(params)}"

    def build_token_request(
        self,
        grant_type: str,
        code: str | None = None,
        refresh_token: str | None = None,
        redirect_uri: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        refresh: bool = False,
    ) -> dict[str, Any]:
        data: dict[str, str] = {"grant_type": grant_type}
        if code:
            data["code"] = code
        if redirect_uri:
            data["redirect_uri"] = redirect_uri
        if client_id:
            data["client_id"] = client_id

        headers: dict[str, str] = {"Content-Type": "application/x-www-form-urlencoded"}
        if client_secret:
            import base64
            credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
            headers["Authorization"] = f"Basic {credentials}"

        return {"data": data, "headers": headers}

    def parse_id_token(self, id_token: str) -> dict[str, Any]:
        parts = id_token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid JWT format")
        import json
        import base64
        payload = parts[1]
        padded = payload + "=" * (4 - len(payload) % 4)
        decoded = base64.urlsafe_b64decode(padded)
        return json.loads(decoded)

    def extract_patient_from_token(self, token_payload: dict[str, Any]) -> str | None:
        return token_payload.get("patient") or token_payload.get("subject", "").split("/")[-1]

    def extract_context(self, token_payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "patient": token_payload.get("patient"),
            "encounter": token_payload.get("encounter"),
            "practitioner": token_payload.get("practitioner"),
            "organization": token_payload.get("organization"),
            "scope": token_payload.get("scope"),
            "need_patient_banner": token_payload.get("need_patient_banner", True),
            "smart_style_url": token_payload.get("smart_style_url"),
        }


smart_backend = SMARTBackend()


@router.get("/authorize")
async def authorize(
    response_type: str = Query(..., description="Must be 'code'"),
    client_id: str = Query(...),
    redirect_uri: str = Query(...),
    scope: str = Query(default="patient/*.read"),
    state: str | None = Query(default=None),
    aud: str | None = Query(default=None),
    launch: str | None = Query(default=None),
):
    if response_type != "code":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="response_type must be 'code'",
        )

    auth_url = smart_backend.get_authorization_url(
        client_id=client_id,
        redirect_uri=redirect_uri,
        scope=scope,
        state=state,
        aud=aud,
        launch=launch,
    )

    logger.info("smart_auth_initiated", client_id=client_id, scope=scope)
    return RedirectResponse(url=auth_url)


@router.get("/.well-known/smart-configuration")
async def smart_configuration():
    return {
        "authorization_endpoint": f"{settings.fhir_auth_server_url}/authorize",
        "token_endpoint": f"{settings.fhir_auth_server_url}/token",
        "token_endpoint_auth_methods": ["client_secret_basic", "client_secret_post", "public"],
        "scopes_supported": [
            "patient/*.read",
            "patient/Observation.read",
            "patient/MedicationRequest.read",
            "patient/Patient.read",
            "patient/CarePlan.read",
            "patient/DiagnosticReport.read",
            "patient/AllergyIntolerance.read",
            "launch",
            "launch/patient",
            "openid",
            "fhirUser",
        ],
        "code_challenge_methods_supported": ["S256"],
        "capability": [
            "launch-standalone",
            "client-public",
            "client-confidential-symmetric",
            "sso-openid-connect",
        ],
    }


@router.get("/.well-known/jwks.json")
async def jwks():
    return {
        "keys": [
            {
                "kty": "RSA",
                "use": "sig",
                "kid": "default-key-1",
                "alg": "RS384",
            }
        ]
    }