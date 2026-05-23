import pytest
from fastapi.testclient import TestClient


class TestAuthEndpoints:
    def test_register_invalid_email(self):
        from main import app
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": "not-an-email",
                    "password": "SecurePass123!",
                },
            )
            assert response.status_code == 422

    def test_register_password_too_short(self):
        from main import app
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": "test2@example.com",
                    "password": "short",
                },
            )
            assert response.status_code == 422

    def test_register_success(self):
        from main import app
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": "test-success@example.com",
                    "password": "SecurePass123!",
                    "full_name": "Test User",
                },
            )
            assert response.status_code == 201
            data = response.json()
            assert data["email"] == "test-success@example.com"
            assert "id" in data

    def test_login_invalid_credentials(self):
        from main import app
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/auth/token",
                data={"username": "nonexistent@example.com", "password": "wrong"},
            )
            assert response.status_code == 401

    def test_health_endpoint(self):
        from main import app
        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert "timestamp" in data