import os
import sys
import types
from unittest.mock import MagicMock, AsyncMock
import pytest

for mod_name in ['slowapi', 'slowapi.util', 'slowapi.middleware', 'slowapi.errors']:
    mod = types.ModuleType(mod_name)
    mod.__file__ = ''
    sys.modules[mod_name] = mod


class _MockLimiter:
    def __init__(self, **kwargs):
        self.key_func = kwargs.get("key_func", lambda x: x)
        self.default_limits = kwargs.get("default_limits", [])


def _slowapi_getattr(name):
    if name == "Limiter":
        return _MockLimiter
    raise AttributeError(f"module 'slowapi' has no attribute '{name}'")


class MockSlowAPIMiddleware:
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        return await self.app(scope, receive, send)

sys.modules['slowapi'].__getattr__ = _slowapi_getattr
sys.modules['slowapi.util'].get_remote_address = MagicMock(return_value="127.0.0.1")
sys.modules['slowapi.middleware'].SlowAPIMiddleware = MockSlowAPIMiddleware
sys.modules['slowapi.errors'].RateLimitExceeded = Exception

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_empoderamiento.db"
os.environ["SECRET_KEY"] = "test-secret-key-for-testing-only-32c"
os.environ["ENCRYPTION_KEY"] = "test-encryption-key-32-chars!!"
os.environ["DEBUG"] = "false"
os.environ["APP_ENV"] = "testing"

import logging
logging.disable(logging.WARNING)

from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

@pytest.fixture(scope="session", autouse=True)
def mock_redis():
    mock_r = AsyncMock()
    mock_r.setex = AsyncMock(return_value=True)
    mock_r.sadd = AsyncMock(return_value=1)
    mock_r.expire = AsyncMock(return_value=True)
    mock_r.delete = AsyncMock(return_value=1)
    mock_r.exists = AsyncMock(return_value=1)
    mock_r.get = AsyncMock(return_value=None)
    mock_r.smembers = AsyncMock(return_value=set())
    mock_r.publish = AsyncMock(return_value=1)
    mock_r.scan = AsyncMock(return_value=(0, []))
    mock_pipe = AsyncMock()
    mock_pipe.execute = AsyncMock(return_value=[])
    mock_r.pipeline = MagicMock(return_value=mock_pipe)

    with patch("app.services.redis_client.get_redis", return_value=mock_r):
        yield mock_r


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session", autouse=True)
async def setup_database():
    import aiosqlite

    async with aiosqlite.connect("./test_empoderamiento.db") as db:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "id VARCHAR(36) PRIMARY KEY, email VARCHAR(255) UNIQUE NOT NULL, "
            "hashed_password VARCHAR(255) NOT NULL, full_name VARCHAR(255), "
            "fhir_patient_id VARCHAR(255), is_active BOOLEAN NOT NULL DEFAULT 1, "
            "is_superuser BOOLEAN NOT NULL DEFAULT 0, "
            "created_at DATETIME DEFAULT CURRENT_TIMESTAMP, "
            "updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        await db.execute(
            "CREATE TABLE IF NOT EXISTS consents ("
            "id VARCHAR(36) PRIMARY KEY, user_id VARCHAR(36) NOT NULL, "
            "consent_type VARCHAR(50) NOT NULL, status VARCHAR(20) NOT NULL, "
            "version VARCHAR(20) NOT NULL, ip_address VARCHAR(45), "
            "user_agent VARCHAR(512), policy_url VARCHAR(500), "
            "consent_text TEXT, granted_at DATETIME, revoked_at DATETIME, "
            "expires_at DATETIME, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        await db.execute(
            "CREATE TABLE IF NOT EXISTS audit_logs ("
            "id VARCHAR(36) PRIMARY KEY, user_id VARCHAR(36), "
            "action VARCHAR(100) NOT NULL, resource_type VARCHAR(50), "
            "resource_id VARCHAR(255), ip_address VARCHAR(45), "
            "user_agent VARCHAR(512), request_method VARCHAR(10), "
            "request_path VARCHAR(500), request_body_hash VARCHAR(64), "
            "response_status INTEGER, metadata_json TEXT, "
            "created_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        await db.execute(
            "CREATE TABLE IF NOT EXISTS glucose_observations ("
            "id VARCHAR(36) PRIMARY KEY, user_id VARCHAR(36) NOT NULL, "
            "fhir_observation_id VARCHAR(255), value FLOAT NOT NULL, "
            "unit VARCHAR(20) NOT NULL, effective_datetime DATETIME NOT NULL, "
            "observation_type VARCHAR(50) NOT NULL, meal_context VARCHAR(50), "
            "loinc_code VARCHAR(20), alert_level VARCHAR(20), "
            "created_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        await db.execute(
            "CREATE TABLE IF NOT EXISTS medications ("
            "id VARCHAR(36) PRIMARY KEY, user_id VARCHAR(36) NOT NULL, "
            "fhir_medication_request_id VARCHAR(255), name VARCHAR(255) NOT NULL, "
            "code VARCHAR(50), dosage VARCHAR(100), frequency VARCHAR(100), "
            "is_active BOOLEAN NOT NULL DEFAULT 1, is_insulin BOOLEAN NOT NULL DEFAULT 0, "
            "created_at DATETIME DEFAULT CURRENT_TIMESTAMP, "
            "updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        await db.execute(
            "CREATE TABLE IF NOT EXISTS patients ("
            "id VARCHAR(64) PRIMARY KEY, identifier_value VARCHAR(128), "
            "family_name VARCHAR(128), given_name VARCHAR(128), "
            "gender VARCHAR(20), birth_date DATE, diabetes_type VARCHAR(50), "
            "created_at DATETIME DEFAULT CURRENT_TIMESTAMP, "
            "updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        await db.execute(
            "CREATE TABLE IF NOT EXISTS glucose_goals ("
            "id VARCHAR(36) PRIMARY KEY, user_id VARCHAR(36) NOT NULL UNIQUE, "
            "pre_meal_min INTEGER DEFAULT 80, pre_meal_max INTEGER DEFAULT 130, "
            "post_meal_max INTEGER DEFAULT 180, bedtime_min INTEGER DEFAULT 100, "
            "bedtime_max INTEGER DEFAULT 150, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, "
            "updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        await db.commit()

    yield

    try:
        os.remove("./test_empoderamiento.db")
    except Exception:
        pass
