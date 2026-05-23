import pytest
from datetime import datetime, timezone
from app.models.consent import Consent, AuditLog, ConsentType, ConsentStatus


class TestConsentModel:
    def test_consent_default_status(self):
        consent = Consent(
            id="test-123",
            user_id="user-456",
            consent_type="habeas_data",
            status="granted",
            version="1.0",
        )
        assert consent.status == "granted"
        assert consent.consent_type == "habeas_data"
        assert consent.version == "1.0"

    def test_consent_is_valid_granted(self):
        consent = Consent(
            id="test-123",
            user_id="user-456",
            consent_type="habeas_data",
            status="granted",
            version="1.0",
            expires_at=datetime(2099, 12, 31, tzinfo=timezone.utc),
        )
        assert consent.is_valid() is True

    def test_consent_is_valid_revoked(self):
        consent = Consent(
            id="test-123",
            user_id="user-456",
            consent_type="habeas_data",
            status="granted",
            version="1.0",
        )
        consent.revoke()
        assert consent.status == "revoked"
        assert consent.revoked_at is not None
        assert consent.is_valid() is False

    def test_consent_is_valid_expired(self):
        consent = Consent(
            id="test-123",
            user_id="user-456",
            consent_type="habeas_data",
            status="granted",
            version="1.0",
            expires_at=datetime(2020, 1, 1, tzinfo=timezone.utc),
        )
        assert consent.is_valid() is False
        assert consent.status == "expired"

    def test_consent_is_valid_denied(self):
        consent = Consent(
            id="test-123",
            user_id="user-456",
            consent_type="habeas_data",
            status="denied",
            version="1.0",
        )
        assert consent.is_valid() is False

    def test_audit_log_model(self):
        log = AuditLog(
            id="log-123",
            user_id="user-456",
            action="CONSENT_GIVEN",
            resource_type="Consent",
            resource_id="consent-789",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            request_method="POST",
            request_path="/api/v1/consent/grant",
            response_status=201,
        )
        assert log.action == "CONSENT_GIVEN"
        assert log.user_id == "user-456"
        assert log.ip_address == "192.168.1.1"
        assert log.response_status == 201

    def test_audit_log_all_fields(self):
        log = AuditLog(
            id="log-full",
            user_id="user-abc",
            action="READ",
            resource_type="Observation",
            resource_id="obs-123",
            ip_address="10.0.0.1",
            user_agent="TestClient/1.0",
            request_method="GET",
            request_path="/api/v1/observations/history",
            request_body_hash="abc123",
            response_status=200,
            metadata_json='{"query": "limit=100"}',
        )
        assert log.action == "READ"
        assert log.request_body_hash == "abc123"
        assert log.metadata_json == '{"query": "limit=100"}'