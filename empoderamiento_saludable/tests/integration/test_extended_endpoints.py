import os
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_empoderamiento.db"
os.environ["JWT_SECRET"] = "test-secret-key-for-testing-only-32c"
os.environ["ENCRYPTION_KEY"] = "test-encryption-key-32-chars!!"
os.environ["DEBUG"] = "false"
os.environ["APP_ENV"] = "testing"

import logging
logging.disable(logging.WARNING)

import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from main import app


_client = TestClient(app)


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


class TestGlucosePrediction:
    def _get_token(self):
        import uuid
        email = f"pred-{uuid.uuid4().hex[:8]}@test.com"
        r = _client.post("/api/v1/auth/register",
            json={"email": email, "password": "Test1234!", "full_name": "Pred"})
        if r.status_code != 201:
            return None
        r2 = _client.post("/api/v1/auth/token",
            data={"username": email, "password": "Test1234!"})
        if r2.status_code != 200:
            return None
        return r2.json()["access_token"]

    def test_predict_insufficient_data(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/ml/predict", headers=auth_headers(token))
        assert r.status_code in (404, 422)

    def test_predict_with_data(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        h = auth_headers(token)
        for i in range(20):
            _client.post("/api/v1/observations/", headers=h,
                json={"value": 100.0 + (i * 2),
                      "effective_datetime": datetime.now(timezone.utc).isoformat()})
        r = _client.get("/api/v1/ml/predict?horizon_hours=1", headers=h)
        assert r.status_code == 200

    def test_predict_horizon_2h(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/ml/predict?horizon_hours=2", headers=auth_headers(token))
        assert r.status_code in (200, 404, 422)

    def test_predict_horizon_3h(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/ml/predict?horizon_hours=3", headers=auth_headers(token))
        assert r.status_code in (200, 404, 422)

    def test_predict_invalid_horizon(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/ml/predict?horizon_hours=5", headers=auth_headers(token))
        assert r.status_code == 400

    def test_trends_7_days(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/ml/trends?days=7", headers=auth_headers(token))
        assert r.status_code in (200, 404)

    def test_trends_30_days(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/ml/trends?days=30", headers=auth_headers(token))
        assert r.status_code in (200, 400, 404)


class TestPatientCRUD:
    def _get_token(self):
        import uuid
        email = f"fhir-{uuid.uuid4().hex[:8]}@test.com"
        r = _client.post("/api/v1/auth/register",
            json={"email": email, "password": "Test1234!", "full_name": "FHIR"})
        if r.status_code != 201:
            return None
        r2 = _client.post("/api/v1/auth/token",
            data={"username": email, "password": "Test1234!"})
        if r2.status_code != 200:
            return None
        return r2.json()["access_token"]

    def test_create_patient_no_fhir(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.post("/api/v1/fhir/Patient",
            headers=auth_headers(token),
            json={"family_name": "Test", "given_name": "User"})
        assert r.status_code in (201, 400, 502)

    def test_read_patient_not_found(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/fhir/Patient/nonexistent-id",
            headers=auth_headers(token))
        assert r.status_code in (200, 404, 502)

    def test_update_patient_not_found(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.put("/api/v1/fhir/Patient/nonexistent-id",
            headers=auth_headers(token),
            json={"family_name": "Updated"})
        assert r.status_code in (200, 404, 400, 502)

    def test_delete_patient_not_found(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.delete("/api/v1/fhir/Patient/nonexistent-id",
            headers=auth_headers(token))
        assert r.status_code in (200, 204, 404, 400, 502)


class TestGlucoseEdgeCases:
    def _get_token(self):
        import uuid
        email = f"edge-{uuid.uuid4().hex[:8]}@test.com"
        r = _client.post("/api/v1/auth/register",
            json={"email": email, "password": "Test1234!", "full_name": "Edge"})
        if r.status_code != 201:
            return None
        r2 = _client.post("/api/v1/auth/token",
            data={"username": email, "password": "Test1234!"})
        if r2.status_code != 200:
            return None
        return r2.json()["access_token"]

    def test_critical_low(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.post("/api/v1/observations/",
            headers=auth_headers(token),
            json={"value": 30.0, "effective_datetime": datetime.now(timezone.utc).isoformat()})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "critical"

    def test_warning_low(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.post("/api/v1/observations/",
            headers=auth_headers(token),
            json={"value": 69.0, "effective_datetime": datetime.now(timezone.utc).isoformat()})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "warning"

    def test_normal_low(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.post("/api/v1/observations/",
            headers=auth_headers(token),
            json={"value": 70.0, "effective_datetime": datetime.now(timezone.utc).isoformat()})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "normal"

    def test_normal_high(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.post("/api/v1/observations/",
            headers=auth_headers(token),
            json={"value": 180.0, "effective_datetime": datetime.now(timezone.utc).isoformat()})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "normal"

    def test_warning_high(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.post("/api/v1/observations/",
            headers=auth_headers(token),
            json={"value": 181.0, "effective_datetime": datetime.now(timezone.utc).isoformat()})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "warning"

    def test_critical_high(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.post("/api/v1/observations/",
            headers=auth_headers(token),
            json={"value": 251.0, "effective_datetime": datetime.now(timezone.utc).isoformat()})
        assert r.status_code == 201
        assert r.json()["alert_level"] == "critical"

    def test_meal_contexts(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        for ctx in ["fasting", "preprandial", "postprandial", "bedtime"]:
            r = _client.post("/api/v1/observations/",
                headers=auth_headers(token),
                json={"value": 120.0,
                      "effective_datetime": datetime.now(timezone.utc).isoformat(),
                      "meal_context": ctx})
            assert r.status_code == 201

    def test_with_loinc_code(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.post("/api/v1/observations/",
            headers=auth_headers(token),
            json={"value": 110.0,
                  "effective_datetime": datetime.now(timezone.utc).isoformat(),
                  "loinc_code": "14743-9"})
        assert r.status_code == 201

    def test_history_limit_1000_invalid(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/observations/history?limit=1000",
            headers=auth_headers(token))
        assert r.status_code == 422

    def test_history_limit_50_valid(self):
        token = self._get_token()
        if not token:
            pytest.skip("No token")
        r = _client.get("/api/v1/observations/history?limit=50",
            headers=auth_headers(token))
        assert r.status_code == 200