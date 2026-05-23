import os
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_empoderamiento.db"
os.environ["JWT_SECRET"] = "test-secret-key-for-testing-only-32c"
os.environ["ENCRYPTION_KEY"] = "test-encryption-key-32-chars!!"
os.environ["DEBUG"] = "false"
os.environ["APP_ENV"] = "testing"

import logging
logging.disable(logging.WARNING)

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def auth_token(client):
    import uuid
    email = f"api-test-{uuid.uuid4().hex[:8]}@test.com"
    r = client.post("/api/v1/auth/register",
        json={"email": email, "password": "Test1234!", "full_name": "API Test User"})
    if r.status_code != 201:
        return None
    r2 = client.post("/api/v1/auth/token",
        data={"username": email, "password": "Test1234!"})
    if r2.status_code != 200:
        return None
    return r2.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


class TestNotifications:
    def test_get_preferences_unauthenticated(self, client):
        r = client.get("/api/v1/notifications/preferences")
        assert r.status_code == 401

    def test_get_preferences_authenticated(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/notifications/preferences", headers=auth_headers(auth_token))
        assert r.status_code == 200
        data = r.json()["data"]
        assert "critical_glucose" in data
        assert data["critical_glucose"] is True

    def test_update_preferences(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.patch("/api/v1/notifications/preferences",
            headers=auth_headers(auth_token),
            json={"daily_reminder": True, "reminder_time": "09:00"})
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["daily_reminder"] is True

    def test_register_push_subscription(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/notifications/push/register",
            headers=auth_headers(auth_token),
            json={"endpoint": "https://push.test/123", "keys": {"p256dh": "k", "auth": "a"}})
        assert r.status_code == 200
        assert "message" in r.json()

    def test_unregister_push_subscription(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.delete("/api/v1/notifications/push/unregister",
            headers=auth_headers(auth_token))
        assert r.status_code == 200

    def test_test_notification_no_subscription(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/notifications/test", headers=auth_headers(auth_token))
        assert r.status_code == 400


class TestTwoFactor:
    def test_2fa_status_unauthenticated(self, client):
        r = client.get("/api/v1/auth/2fa/status")
        assert r.status_code == 401

    def test_2fa_status_authenticated(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/auth/2fa/status", headers=auth_headers(auth_token))
        assert r.status_code == 200
        assert r.json()["totp_enabled"] is False

    def test_totp_setup(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/auth/2fa/totp/setup", headers=auth_headers(auth_token))
        assert r.status_code == 200
        data = r.json()
        assert "secret" in data
        assert data["secret"].isalnum()

    def test_totp_verify_invalid(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/auth/2fa/totp/verify",
            headers=auth_headers(auth_token), json={"code": "000000"})
        assert r.status_code == 400

    def test_totp_validate_invalid(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/auth/2fa/totp/validate",
            headers=auth_headers(auth_token), json={"code": "000000"})
        assert r.status_code == 400


class TestSecurity:
    def test_security_headers_check(self, client):
        r = client.get("/api/v1/security/headers")
        assert r.status_code == 200
        data = r.json()
        assert "score" in data
        assert 0 <= data["score"] <= 100

    def test_password_strength_weak(self, client):
        r = client.get("/api/v1/security/password-strength?password=abc")
        assert r.status_code == 200
        assert r.json()["strength"] in ("weak", "medium")

    def test_password_strength_strong(self, client):
        r = client.get("/api/v1/security/password-strength?password=MyStr0ng!P@ss2024")
        assert r.status_code == 200
        assert r.json()["strength"] == "strong"

    def test_active_sessions_authenticated(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/security/active-sessions", headers=auth_headers(auth_token))
        assert r.status_code == 200
        assert "sessions" in r.json()

    def test_generate_api_key(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/security/generate-api-key", headers=auth_headers(auth_token))
        assert r.status_code == 200
        assert r.json()["api_key"].startswith("emp_")

    def test_login_history(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/security/login-history", headers=auth_headers(auth_token))
        assert r.status_code == 200

    def test_audit_summary(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/security/audit-summary", headers=auth_headers(auth_token))
        assert r.status_code == 200
        assert "total_audit_events_30d" in r.json()


class TestConsent:
    def test_get_policy(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/consent/policy", headers=auth_headers(auth_token))
        assert r.status_code == 200
        data = r.json()
        assert "consent_types" in data or "version" in data

    def test_grant_habeas_data(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/consent/grant",
            headers=auth_headers(auth_token),
            json={"granted": True, "consent_type": "habeas_data", "version": "1.0"})
        assert r.status_code == 200
        data = r.json()
        if "data" in data:
            assert data["data"]["consent_given"] is True or data["data"]["is_valid"] is True

    def test_get_my_consents(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/consent/me", headers=auth_headers(auth_token))
        assert r.status_code == 200

    def test_revoke_consent(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        client.post("/api/v1/consent/grant",
            headers=auth_headers(auth_token),
            json={"granted": True, "consent_type": "habeas_data", "version": "1.0"})
        r = client.post("/api/v1/consent/revoke",
            headers=auth_headers(auth_token),
            json={"consent_type": "habeas_data"})
        assert r.status_code == 200

    def test_audit_logs(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/consent/audit/me", headers=auth_headers(auth_token))
        assert r.status_code == 200

    def test_consent_unauthenticated(self, client):
        r = client.get("/api/v1/consent/me")
        assert r.status_code == 401


class TestHealthIntegrations:
    def test_apple_health_status(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/health-integrations/apple-health/status",
            headers=auth_headers(auth_token))
        assert r.status_code == 200
        assert r.json()["connected"] is False

    def test_google_fit_status(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/health-integrations/google-fit/status",
            headers=auth_headers(auth_token))
        assert r.status_code == 200
        assert r.json()["connected"] is False

    def test_apple_health_connect_error(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/health-integrations/apple-health/connect",
            headers=auth_headers(auth_token),
            json={"authorization_code": "x", "redirect_uri": "test://cb"})
        assert r.status_code == 400

    def test_google_fit_connect_error(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/health-integrations/google-fit/connect",
            headers=auth_headers(auth_token),
            json={"authorization_code": "x", "redirect_uri": "test://cb"})
        assert r.status_code == 400

    def test_disconnect_apple_health(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.delete("/api/v1/health-integrations/apple-health/disconnect",
            headers=auth_headers(auth_token))
        assert r.status_code == 200

    def test_disconnect_google_fit(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.delete("/api/v1/health-integrations/google-fit/disconnect",
            headers=auth_headers(auth_token))
        assert r.status_code == 200

    def test_import_health_data(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/health-integrations/import",
            headers=auth_headers(auth_token),
            json={"readings": [{"value": 120, "startDate": "2026-01-15T10:00:00Z"}], "source": "apple_health"})
        assert r.status_code == 200


class TestWebSocket:
    def test_ws_status(self, client):
        r = client.get("/api/v1/ws/status")
        assert r.status_code == 200
        assert r.json()["status"] == "available"

    def test_ws_unauthenticated(self, client):
        r = client.websocket_connect("/api/v1/ws/glucose/bad-token")
        with pytest.raises(Exception):
            r.accept()


class TestGlucoseObservations:
    def test_post_critical_low(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/observations/",
            headers=auth_headers(auth_token),
            json={"value": 45.0, "effective_datetime": "2026-01-15T10:00:00Z"})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "critical"

    def test_post_normal(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/observations/",
            headers=auth_headers(auth_token),
            json={"value": 110.0, "effective_datetime": "2026-01-15T11:00:00Z"})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "normal"

    def test_post_warning_high(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/observations/",
            headers=auth_headers(auth_token),
            json={"value": 200.0, "effective_datetime": "2026-01-15T12:00:00Z"})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "warning"

    def test_get_history(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/observations/history?days=7", headers=auth_headers(auth_token))
        assert r.status_code == 200

    def test_get_latest_alert(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/observations/alerts/latest", headers=auth_headers(auth_token))
        assert r.status_code == 200


class TestCGMIngestion:
    @pytest.fixture(scope="class")
    def cgm_token(self, client):
        import uuid
        email = f"cgm-test-{uuid.uuid4().hex[:8]}@test.com"
        r = client.post("/api/v1/auth/register",
            json={"email": email, "password": "Test1234!", "full_name": "CGM Test"})
        if r.status_code != 201:
            return None, None
        r2 = client.post("/api/v1/auth/token",
            data={"username": email, "password": "Test1234!"})
        if r2.status_code != 200:
            return None, None
        token = r2.json()["access_token"]
        rh = {"Authorization": f"Bearer {token}"}
        try:
            r3 = client.post("/api/v1/fhir/Patient",
                headers=rh, json={"family_name": "CGM", "given_name": "Test"})
            if r3.status_code not in (200, 201):
                return None, None
            resp_data = r3.json()
            body = resp_data.get("data", resp_data)
            if not body.get("linked"):
                return None, None
        except Exception:
            return None, None
        return token, rh

    def test_upload_readings(self, client, cgm_token):
        token, headers = cgm_token
        if not token:
            pytest.skip("FHIR server not available or user not linked")
        r = client.post("/api/v1/cgm/upload",
            headers=headers,
            json={
                "source": "dexcom_g6",
                "device_id": "test-dev-123",
                "readings": [
                    {"value": 110, "timestamp": "2026-01-15T10:00:00Z", "trend": "flat"},
                    {"value": 115, "timestamp": "2026-01-15T10:05:00Z", "trend": "rising"},
                ]
            })
        assert r.status_code == 201

    def test_register_device(self, client, cgm_token):
        token, headers = cgm_token
        if not token:
            pytest.skip("FHIR server not available or user not linked")
        import uuid
        device_id = f"test-g7-{uuid.uuid4().hex}"
        r = client.post(f"/api/v1/cgm/device/register/{device_id}/dexcom_g7",
            headers=headers)
        assert r.status_code == 201

    def test_list_devices(self, client, cgm_token):
        token, headers = cgm_token
        if not token:
            pytest.skip("FHIR server not available or user not linked")
        r = client.get("/api/v1/cgm/devices", headers=headers)
        assert r.status_code == 200


class TestMLPredictions:
    @pytest.fixture(scope="class")
    def ml_token(self, client):
        import uuid
        from datetime import datetime, timedelta
        email = f"ml-test-{uuid.uuid4().hex[:8]}@test.com"
        r = client.post("/api/v1/auth/register",
            json={"email": email, "password": "Test1234!", "full_name": "ML Test"})
        if r.status_code != 201:
            return None
        r2 = client.post("/api/v1/auth/token",
            data={"username": email, "password": "Test1234!"})
        if r2.status_code != 200:
            return None
        token = r2.json()["access_token"]
        for i in range(20):
            client.post("/api/v1/observations/",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "value": 100.0 + (i * 3),
                    "effective_datetime": (datetime.now() - timedelta(hours=i)).isoformat() + "Z"
                })
        return token

    def test_predict(self, client, ml_token):
        if not ml_token:
            pytest.skip("No ml token")
        r = client.get("/api/v1/ml/predict?horizon_minutes=30",
            headers=auth_headers(ml_token))
        assert r.status_code == 200

    def test_trends(self, client, ml_token):
        if not ml_token:
            pytest.skip("No ml token")
        r = client.get("/api/v1/ml/trends?days=7", headers=auth_headers(ml_token))
        assert r.status_code == 200


class TestAuditMiddleware:
    def test_health_logged(self, client):
        r = client.get("/health")
        assert r.status_code == 200


class TestRateLimiting:
    def test_multiple_register(self, client):
        for i in range(3):
            r = client.post("/api/v1/auth/register",
                json={"email": f"rate{i}@test.com", "password": "Test1234!"})
            assert r.status_code in (201, 400, 422)


class TestHL7Conversion:
    @pytest.fixture(scope="class")
    def hl7_token(self, client):
        import uuid
        email = f"hl7-test-{uuid.uuid4().hex[:8]}@test.com"
        r = client.post("/api/v1/auth/register",
            json={"email": email, "password": "Test1234!", "full_name": "HL7 Test"})
        if r.status_code != 201:
            return None
        r2 = client.post("/api/v1/auth/token",
            data={"username": email, "password": "Test1234!"})
        if r2.status_code != 200:
            return None
        token = r2.json()["access_token"]
        try:
            r3 = client.post("/api/v1/fhir/Patient",
                headers={"Authorization": f"Bearer {token}"},
                json={"family_name": "HL7", "given_name": "Test"})
            if r3.status_code not in (200, 201):
                return None
            resp_data = r3.json()
            body = resp_data.get("data", resp_data)
            if not body.get("linked"):
                return None
        except Exception:
            return None
        return token

    def test_hl7_convert_unauthenticated(self, client):
        r = client.post("/api/v1/hl7/convert",
            json={"hl7_message": "MSH|^~\\&|TEST"})
        assert r.status_code == 401

    def test_hl7_convert_authenticated(self, client, hl7_token):
        if not hl7_token:
            pytest.skip("No hl7 token")
        r = client.post("/api/v1/hl7/convert",
            headers=auth_headers(hl7_token),
            json={"hl7_message": "MSH|^~\\&|LAB|FACILITY|EHR|HOSP|20260115103000||ORU^R01|1|P|2.5\rPID|1||12345^^^HOSP||Smith^John||19800101|M\rOBX|1|NM|2339-0^Glucose^LN||120|mg/dL|70-100|N|||F"})
        assert r.status_code == 200


class TestAIInsights:
    def test_ai_summary(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.get("/api/v1/ai/summary", headers=auth_headers(auth_token))
        assert r.status_code == 200

    def test_ai_insights(self, client, auth_token):
        if not auth_token:
            pytest.skip("No auth token")
        r = client.post("/api/v1/ai/insights",
            headers=auth_headers(auth_token),
            json={"query": "cual es mi tendencia de glucosa?"})
        assert r.status_code == 200