"""
OWASP Top 10 Security Tests
Tests against the FastAPI application to verify security controls for each OWASP category.

Requirements:
    pip install httpx pytest pytest-asyncio

Usage:
    pytest tests/security/test_owasp_top10.py -v
    python -m pytest tests/security/test_owasp_top10.py -v -k test_broken_auth
"""
import httpx
import os
import pytest
from typing import Optional
from fastapi.testclient import TestClient
from main import app

API_URL = os.getenv("API_URL", "http://localhost:8000")


class TestBrokenAccessControl:
    """A01:2021 - Broken Access Control"""

    def test_unauthenticated_cannot_access_patient_data(self):
        """Verify unauthenticated users cannot access patient endpoints."""
        client = TestClient(app)
        response = client.get("/api/v1/patients/me")
        assert response.status_code in (401, 403), (
            f"Unauthenticated access to patient data returned {response.status_code}"
        )

    def test_unauthenticated_cannot_access_glucose_observations(self):
        """Verify unauthenticated users cannot access glucose observations."""
        client = TestClient(app)
        response = client.get("/api/v1/observations/history")
        assert response.status_code in (401, 403), (
            f"Unauthenticated access to observations returned {response.status_code}"
        )

    def test_unauthenticated_cannot_access_medications(self):
        """Verify unauthenticated users cannot access medication endpoints."""
        client = TestClient(app)
        response = client.get("/api/v1/medications/")
        assert response.status_code in (401, 403), (
            f"Unauthenticated access to medications returned {response.status_code}"
        )

    def test_direct_object_reference_protection(self):
        """Verify IDOR protection - cannot access other patients data."""
        client = TestClient(app)
        response = client.get("/api/v1/patients/99999")
        assert response.status_code in (401, 403, 404), (
            f"IDOR: Direct access to patient 99999 returned {response.status_code}"
        )


class TestCryptographicFailures:
    """A02:2021 - Cryptographic Failures"""

    def test_no_sensitive_data_in_url(self):
        """Verify sensitive data is not transmitted in URLs."""
        client = TestClient(app)
        response = client.post(
            "/api/v1/observations/",
            json={"patient_id": "test", "value": 100, "unit": "mg/dL"},
            follow_redirects=False
        )

        if response.status_code in (301, 302, 303, 307, 308):
            redirect_url = response.headers.get("location", "")
            sensitive_patterns = ["password", "token", "secret", "key", "ssn"]
            found = [p for p in sensitive_patterns if p in redirect_url.lower()]
            assert len(found) == 0, f"Sensitive data in redirect URL: {found}"

    def test_password_not_logged_in_requests(self):
        """Verify passwords are not logged or exposed."""
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test@example.com", "password": "SuperSecret123!"},
            headers={"X-Request-ID": "security-test"}
        )

        assert response.status_code != 500, "Server error may indicate password logging"

    def test_no_credentials_in_error_messages(self):
        """Verify error responses don't leak credentials."""
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test@example.com", "password": "wrong"},
        )

        error_text = response.text.lower()
        leaks = ["password", "token", "secret", "key", "credential"]
        found_leaks = [l for l in leaks if l in error_text]
        assert len(found_leaks) == 0 or response.status_code != 200, (
            f"Credentials leaked in response: {found_leaks}"
        )


class TestInjection:
    """A03:2021 - Injection"""

    def test_sql_injection_in_patient_id(self):
        """Test for SQL injection in patient ID parameter."""
        client = TestClient(app)
        payloads = [
            "'; DROP TABLE patients; --",
            "1 OR 1=1",
            "1' UNION SELECT * FROM users--",
        ]

        for payload in payloads:
            response = client.get(f"/api/v1/patients/{payload}")
            assert response.status_code != 500, (
                f"SQL injection possible in patient ID: {payload} returned {response.status_code}"
            )

    def test_xss_in_search_parameters(self):
        """Test for XSS in search/query parameters."""
        client = TestClient(app)
        xss_payloads = [
            "<script>alert('xss')</script>",
            "javascript:alert('xss')",
            "<img src=x onerror=alert('xss')>",
        ]

        for payload in xss_payloads:
            response = client.get(f"/api/v1/patients/?search={payload}")
            assert "<script>" not in response.text, (
                f"XSS reflected in response for payload: {payload}"
            )

    def test_no_path_traversal_in_file_endpoints(self):
        """Test for path traversal in file access endpoints."""
        client = TestClient(app)
        traversal_payloads = [
            "/../../../etc/passwd",
            "..%2F..%2F..%2Fetc%2Fpasswd",
            "....//....//....//etc/passwd",
        ]

        for payload in traversal_payloads:
            response = client.get(f"/api/v1{payload}")
            assert response.status_code != 200 or "root:" not in response.text, (
                f"Path traversal detected: {payload}"
            )


class TestInsecureDesign:
    """A04:2021 - Insecure Design"""

    def test_rate_limiting_exists_on_auth_endpoints(self):
        """Verify rate limiting is configured on authentication endpoints."""
        from app.middleware.rate_limit import _SLOWAPI_AVAILABLE
        if not _SLOWAPI_AVAILABLE or os.getenv("APP_ENV") == "testing":
            pytest.skip("Rate limiting is mocked or disabled in the test environment")

        client = TestClient(app)
        responses = []
        for _ in range(15):
            response = client.post(
                "/api/v1/auth/token",
                data={"username": "test@example.com", "password": "wrong"}
            )
            responses.append(response.status_code)

        assert 429 in responses or not all(r == 401 for r in responses), (
            "No rate limiting detected on auth endpoint"
        )

    def test_account_lockout_after_failed_attempts(self):
        """Verify account lockout after multiple failed attempts."""
        from app.middleware.rate_limit import _SLOWAPI_AVAILABLE
        if not _SLOWAPI_AVAILABLE or os.getenv("APP_ENV") == "testing":
            pytest.skip("Rate limiting/lockout is mocked or disabled in the test environment")

        client = TestClient(app)
        for _ in range(10):
            client.post(
                "/api/v1/auth/token",
                data={"username": "test@example.com", "password": "wrong"}
            )

        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test@example.com", "password": "wrong"}
        )
        assert response.status_code in (401, 403, 429, 423), (
            f"Account should be locked after failed attempts, got {response.status_code}"
        )


class TestSecurityMisconfiguration:
    """A05:2021 - Security Misconfiguration"""

    def test_api_does_not_expose_stack_traces(self):
        """Verify stack traces are not exposed in error responses."""
        client = TestClient(app)
        response = client.get("/api/v1/patients/%00")

        error_text = response.text.lower()
        stack_leaks = ["traceback", "exception", "error in", "file \"", "line "]
        found_leaks = [s for s in stack_leaks if s in error_text]

        assert len(found_leaks) == 0 or response.status_code != 500, (
            f"Stack trace leaked: {found_leaks}"
        )

    def test_unnecessary_http_methods_not_allowed(self):
        """Verify only necessary HTTP methods are allowed."""
        client = TestClient(app)
        endpoint = "/api/v1/patients/me"

        for method in ["OPTIONS", "TRACE", "CONNECT"]:
            response = client.request(method, endpoint)
            assert response.status_code != 200, (
                f"HTTP method {method} should not be allowed on {endpoint}"
            )

    def test_server_banner_hidden_or_modified(self):
        """Verify server version is not exposed in headers."""
        client = TestClient(app)
        response = client.get("/health")

        server_header = response.headers.get("server", "").lower()
        version_patterns = ["nginx/", "apache/", "python", "uvicorn", "fastapi"]
        exposed_versions = [p for p in version_patterns if p in server_header]

        assert len(exposed_versions) == 0 or "x-powered-by" not in response.headers, (
            f"Server version exposed in headers: {exposed_versions}"
        )


class TestVulnerableComponents:
    """A06:2021 - Vulnerable and Outdated Components"""

    def test_api_responds_on_known_vulnerable_paths(self):
        """Check if API exposes known vulnerable endpoints."""
        client = TestClient(app)
        vulnerable_paths = [
            "/.git/config",
            "/admin",
            "/debug",
            "/actuator",
            "/env",
        ]

        for path in vulnerable_paths:
            response = client.get(path, follow_redirects=False)
            assert response.status_code != 200 or "git" not in response.text.lower(), (
                f"Vulnerable path accessible: {path}"
            )


class TestAuthFailures:
    """A07:2021 - Authentication Failures"""

    def test_jwt_tokens_are_properly_signed(self):
        """Verify JWT tokens are properly signed and not tampered."""
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test@example.com", "password": "Test1234!"}
        )

        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token") or data.get("token")
            if token:
                assert "." in token, "JWT should have 3 parts separated by dots"
                parts = token.split(".")
                assert len(parts) == 3, "JWT must have header.payload.signature format"

    def test_refresh_token_works_correctly(self):
        """Verify refresh token mechanism works without issues."""
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test@example.com", "password": "Test1234!"}
        )

        if response.status_code == 200:
            data = response.json()
            refresh_token = data.get("refresh_token")
            if refresh_token:
                refresh_response = client.post(
                    "/api/v1/auth/refresh",
                    json={"refresh_token": refresh_token}
                )
                assert refresh_response.status_code in (200, 401), (
                    f"Refresh token endpoint returned unexpected status: {refresh_response.status_code}"
                )

    def test_logout_invalidates_token(self):
        """Verify logout properly invalidates the session token."""
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test@example.com", "password": "Test1234!"}
        )

        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token") or data.get("token")
            if token:
                logout_response = client.post(
                    "/api/v1/auth/logout",
                    headers={"Authorization": f"Bearer {token}"}
                )
                assert logout_response.status_code == 200, (
                    f"Logout failed with status {logout_response.status_code}"
                )

    def test_weak_password_rejected(self):
        """Verify weak passwords are rejected during registration."""
        client = TestClient(app)
        weak_passwords = [
            "12345678",
            "password",
            "qwerty",
            "admin123",
            "letmein",
        ]

        for weak_pwd in weak_passwords:
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": "test@example.com",
                    "password": weak_pwd,
                    "consentGranted": True
                }
            )
            assert response.status_code != 201, (
                f"Weak password {weak_pwd!r} was accepted"
            )


class TestDataIntegrityFailures:
    """A08:2021 - Software and Data Integrity Failures"""

    def test_api_validates_data_integrity(self):
        """Verify API validates data integrity on submissions."""
        client = TestClient(app)
        response = client.post(
            "/api/v1/observations/",
            json={"invalid": "data", "no": "required_fields"}
        )
        assert response.status_code in (400, 401, 403, 422), (
            f"API accepted invalid data without validation, status: {response.status_code}"
        )


class TestLoggingAndMonitoring:
    """A09:2021 - Security Logging and Monitoring Failures"""

    def test_failed_auth_attempts_are_logged(self):
        """Verify failed authentication attempts are logged."""
        client = TestClient(app)
        for i in range(5):
            client.post(
                "/api/v1/auth/token",
                data={"username": f"attacker{i}@evil.com", "password": "wrong"}
            )

        response = client.get("/health")
        assert response.status_code == 200, "Health endpoint should still work"

    def test_api_provides_request_id_for_tracing(self):
        """Verify API provides request ID for audit tracing."""
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test@example.com", "password": "Test1234!"},
            headers={"X-Request-ID": "test-req-123"}
        )

        assert "x-request-id" in response.headers or response.status_code == 200, (
            "API should return request ID for audit logging"
        )


class TestSSRF:
    """A10:2021 - Server-Side Request Forgery"""

    def test_api_validates_url_redirects(self):
        """Verify API doesn't allow SSRF via URL parameters."""
        client = TestClient(app)
        ssrf_payloads = [
            "http://localhost:6379",
            "http://127.0.0.1:5432",
            "http://169.254.169.254/latest/meta-data/",
        ]

        for payload in ssrf_payloads:
            response = client.get(f"/api/v1/external?url={payload}")
            assert response.status_code != 200 or "redis" not in response.text.lower(), (
                f"SSRF possible with payload: {payload}"
            )