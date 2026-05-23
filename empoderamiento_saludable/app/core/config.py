from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, model_validator
import sys


# Valores por defecto inseguros — se detectan en validación de arranque
_INSECURE_DEFAULTS = {
    "change-me",
    "change-this-32-byte-key-here!!",
    "super-secret-key-for-development-only",
    "super-secret-key-for-production-min-32chars",
    "test-secret-key-for-testing-only-32c",
    "test-encryption-key-32-chars!!",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Empoderamiento Saludable"
    app_env: str = Field(default="development", validation_alias="APP_ENV")
    debug: bool = Field(default=False, validation_alias="DEBUG")

    # ── Secretos críticos ──────────────────────────────────────────
    secret_key: str = Field(default="change-me", validation_alias="SECRET_KEY")
    encryption_key: str = Field(
        default="change-this-32-byte-key-here!!",
        validation_alias="ENCRYPTION_KEY",
    )

    # ── Base de datos ──────────────────────────────────────────────
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:secure_password_here@db:5432/empoderamiento_db",
        validation_alias="DATABASE_URL",
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        validation_alias="REDIS_URL",
    )

    # ── FHIR ───────────────────────────────────────────────────────
    fhir_server_url: str = Field(
        default="http://localhost:8080/fhir",
        validation_alias="FHIR_SERVER_URL",
    )
    fhir_auth_server_url: str = Field(
        default="http://localhost:8080/auth",
        validation_alias="FHIR_AUTH_SERVER_URL",
    )

    # ── IA ─────────────────────────────────────────────────────────
    anthropic_api_key: str = Field(default="", validation_alias="ANTHROPIC_API_KEY")
    anthropic_model: str = Field(
        default="claude-sonnet-4-20250514",
        validation_alias="ANTHROPIC_MODEL",
    )

    # ── Push notifications ─────────────────────────────────────────
    vapid_private_key: str = Field(default="", validation_alias="VAPID_PRIVATE_KEY")
    vapid_public_key: str = Field(default="", validation_alias="VAPID_PUBLIC_KEY")

    # ── CORS y app ─────────────────────────────────────────────────
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost"]
    log_level: str = "INFO"

    # ── JWT ────────────────────────────────────────────────────────
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """
        En producción, falla el arranque si se detectan secretos inseguros.
        En testing, permite valores de prueba explícitos.
        """
        is_production = self.app_env == "production"
        is_testing = self.app_env == "testing"

        if is_production:
            errors = []

            if self.secret_key in _INSECURE_DEFAULTS:
                errors.append(
                    "SECRET_KEY usa un valor por defecto inseguro. "
                    "Genera uno con: openssl rand -hex 32"
                )

            if self.encryption_key in _INSECURE_DEFAULTS:
                errors.append(
                    "ENCRYPTION_KEY usa un valor por defecto inseguro. "
                    "Debe ser exactamente 32 caracteres únicos."
                )

            if len(self.encryption_key) < 32:
                errors.append(
                    f"ENCRYPTION_KEY tiene {len(self.encryption_key)} caracteres. "
                    "Debe tener exactamente 32."
                )

            if not self.anthropic_api_key or self.anthropic_api_key in ("dummy-key", ""):
                errors.append(
                    "ANTHROPIC_API_KEY no está configurada. "
                    "Obtén una en https://console.anthropic.com"
                )

            if errors:
                print("\n" + "=" * 60, file=sys.stderr)
                print("ERROR CRÍTICO DE CONFIGURACIÓN — ARRANQUE BLOQUEADO", file=sys.stderr)
                print("=" * 60, file=sys.stderr)
                for i, err in enumerate(errors, 1):
                    print(f"  {i}. {err}", file=sys.stderr)
                print("=" * 60 + "\n", file=sys.stderr)
                sys.exit(1)

        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_testing(self) -> bool:
        return self.app_env == "testing"

    @property
    def encryption_key_bytes(self) -> bytes:
        """Retorna la clave de cifrado como bytes de exactamente 32 bytes."""
        key = self.encryption_key.encode()[:32]
        return key.ljust(32, b"\x00")


settings = Settings()
