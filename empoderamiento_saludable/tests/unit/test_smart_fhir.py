import pytest
from app.services.fhir.smart_backend import SMARTBackend, smart_backend


class TestSMARTBackend:
    def test_get_authorization_url(self):
        url = smart_backend.get_authorization_url(
            client_id="test-client",
            redirect_uri="https://app.example.com/callback",
            scope="patient/*.read",
            state="random-state-123",
            aud="http://fhir-server/fhir",
        )
        assert "response_type=code" in url
        assert "client_id=test-client" in url
        assert "redirect_uri=https%3A%2F%2Fapp.example.com%2Fcallback" in url
        assert "scope=patient%2F" in url
        assert ".read" in url
        assert "state=random-state-123" in url
        assert "aud=http%3A%2F%2Ffhir-server%2Ffhir" in url

    def test_get_authorization_url_with_launch(self):
        url = smart_backend.get_authorization_url(
            client_id="test-client",
            redirect_uri="https://app.example.com/callback",
            scope="patient/*.read launch/patient",
            launch="launch-123",
        )
        assert "launch=launch-123" in url

    def test_parse_id_token_valid(self):
        import base64
        import json
        header = base64.urlsafe_b64encode(b'{"alg":"RS384","typ":"JWT"}').decode().rstrip("=")
        payload = base64.urlsafe_b64encode(json.dumps({"patient": "patient-123", "sub": "user-456"}).encode()).decode().rstrip("=")
        signature = "test_signature"
        token = f"{header}.{payload}.{signature}"

        parsed = smart_backend.parse_id_token(token)
        assert parsed["patient"] == "patient-123"
        assert parsed["sub"] == "user-456"

    def test_parse_id_token_invalid(self):
        with pytest.raises(ValueError, match="Invalid JWT format"):
            smart_backend.parse_id_token("not.a.valid.jwt.token")

    def test_extract_patient_from_token(self):
        token = {"patient": "patient-789"}
        assert smart_backend.extract_patient_from_token(token) == "patient-789"

    def test_extract_patient_from_subject(self):
        token = {"subject": "Patient/patient-abc"}
        assert smart_backend.extract_patient_from_token(token) == "patient-abc"

    def test_extract_context(self):
        token = {
            "patient": "patient-123",
            "encounter": "encounter-456",
            "practitioner": "practitioner-789",
            "organization": "org-000",
            "scope": "patient/*.read",
            "need_patient_banner": False,
        }
        ctx = smart_backend.extract_context(token)
        assert ctx["patient"] == "patient-123"
        assert ctx["encounter"] == "encounter-456"
        assert ctx["practitioner"] == "practitioner-789"
        assert ctx["need_patient_banner"] is False

    def test_smart_configuration_endpoint(self):
        from fastapi.testclient import TestClient
        from main import app
        client = TestClient(app)
        response = client.get("/api/v1/smart/.well-known/smart-configuration")
        assert response.status_code == 200
        data = response.json()
        assert "authorization_endpoint" in data
        assert "token_endpoint" in data
        assert "scopes_supported" in data
        assert "patient/*.read" in data["scopes_supported"]