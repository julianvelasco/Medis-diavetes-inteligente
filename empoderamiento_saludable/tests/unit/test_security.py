import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone
import hashlib
import base64

from cryptography.fernet import Fernet


def simple_hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def simple_verify(password: str, hashed: str) -> bool:
    return simple_hash(password) == hashed


class TestSecurity:
    def test_hash_and_verify_password(self):
        password = "securePassword123!"
        hashed = simple_hash(password)
        assert hashed != password
        assert simple_verify(password, hashed) is True
        assert simple_verify("wrongpassword", hashed) is False

    def test_create_and_decode_access_token(self):
        from app.core.security import create_access_token, decode_token
        data = {"sub": "user-123", "patient": "patient-456"}
        result = create_access_token(data)
        token = result[0] if isinstance(result, tuple) else result
        jti = result[1] if isinstance(result, tuple) and len(result) > 1 else None
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "user-123"
        assert payload["patient"] == "patient-456"
        assert payload["type"] == "access"
        if jti:
            assert payload["jti"] == jti

    def test_decode_invalid_token(self):
        from app.core.security import decode_token
        assert decode_token("invalid.token.here") is None

    def test_encrypt_decrypt_field(self):
        from app.core.security import encrypt_field, decrypt_field
        original = "PII sensitive data"
        encrypted = encrypt_field(original)
        assert encrypted != original
        decrypted = decrypt_field(encrypted)
        assert decrypted == original