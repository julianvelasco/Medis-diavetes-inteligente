"""
Script de rotación de ENCRYPTION_KEY
=====================================
Re-cifra todos los campos PII en la base de datos usando la clave antigua
y la nueva clave, sin downtime.

Uso:
    OLD_ENCRYPTION_KEY="<clave actual 32 chars>" \
    NEW_ENCRYPTION_KEY="<nueva clave 32 chars>" \
    DATABASE_URL="postgresql+asyncpg://..." \
    python3 scripts/rotate_encryption_key.py

Campos que se re-cifran (cuando se implemente EncryptedFieldMixin):
    - users.full_name
    - users.email (si se cifra en el futuro)

Actualmente el script sirve como plantilla para cuando se agregue
el cifrado de campos PII en los modelos.
"""

import asyncio
import base64
import os
import sys
from datetime import datetime

# ── Validar variables de entorno ──────────────────────────────
OLD_KEY = os.environ.get("OLD_ENCRYPTION_KEY", "")
NEW_KEY = os.environ.get("NEW_ENCRYPTION_KEY", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

if not OLD_KEY or not NEW_KEY or not DATABASE_URL:
    print("ERROR: Se requieren las variables de entorno:")
    print("  OLD_ENCRYPTION_KEY  — clave de cifrado actual (32 chars)")
    print("  NEW_ENCRYPTION_KEY  — nueva clave de cifrado (32 chars)")
    print("  DATABASE_URL        — URL de conexión a PostgreSQL")
    sys.exit(1)

if len(OLD_KEY) < 32:
    print(f"ERROR: OLD_ENCRYPTION_KEY tiene {len(OLD_KEY)} chars. Debe tener 32.")
    sys.exit(1)

if len(NEW_KEY) < 32:
    print(f"ERROR: NEW_ENCRYPTION_KEY tiene {len(NEW_KEY)} chars. Debe tener 32.")
    sys.exit(1)

if OLD_KEY == NEW_KEY:
    print("ERROR: OLD_ENCRYPTION_KEY y NEW_ENCRYPTION_KEY son iguales. No hay nada que rotar.")
    sys.exit(1)


def make_fernet(key: str):
    from cryptography.fernet import Fernet
    key_bytes = key.encode()[:32].ljust(32, b"\x00")
    return Fernet(base64.urlsafe_b64encode(key_bytes))


def decrypt_with_old(value: str) -> str:
    fernet = make_fernet(OLD_KEY)
    return fernet.decrypt(value.encode()).decode()


def encrypt_with_new(value: str) -> str:
    fernet = make_fernet(NEW_KEY)
    return fernet.encrypt(value.encode()).decode()


def re_encrypt(value: str) -> str:
    """Descifra con clave vieja y cifra con clave nueva."""
    plain = decrypt_with_old(value)
    return encrypt_with_new(plain)


async def rotate_keys():
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
    from sqlalchemy import text

    print(f"\n{'='*60}")
    print("ROTACIÓN DE ENCRYPTION_KEY — Empoderamiento Saludable")
    print(f"{'='*60}")
    print(f"Inicio: {datetime.now().isoformat()}")
    print(f"Base de datos: {DATABASE_URL.split('@')[-1]}")  # Ocultar credenciales
    print()

    engine = create_async_engine(DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    stats = {
        "users_processed": 0,
        "users_skipped": 0,
        "errors": 0,
    }

    async with session_factory() as session:
        # ── Re-cifrar campos de usuarios ──────────────────────────
        # Actualmente full_name no está cifrado en el modelo.
        # Este bloque es la plantilla para cuando se agregue EncryptedFieldMixin.
        #
        # Ejemplo de cómo se vería con campos cifrados:
        #
        # result = await session.execute(text("SELECT id, full_name_encrypted FROM users"))
        # rows = result.fetchall()
        # print(f"Procesando {len(rows)} usuarios...")
        #
        # for row in rows:
        #     try:
        #         new_encrypted = re_encrypt(row.full_name_encrypted)
        #         await session.execute(
        #             text("UPDATE users SET full_name_encrypted = :val WHERE id = :id"),
        #             {"val": new_encrypted, "id": row.id}
        #         )
        #         stats["users_processed"] += 1
        #     except Exception as e:
        #         print(f"  ERROR en usuario {row.id}: {e}")
        #         stats["errors"] += 1
        #
        # await session.commit()

        # Por ahora, verificar conectividad y contar registros
        result = await session.execute(text("SELECT COUNT(*) FROM users"))
        user_count = result.scalar()
        print(f"Usuarios en base de datos: {user_count}")
        print()
        print("NOTA: Los campos PII aún no están cifrados en el modelo User.")
        print("Cuando se implemente EncryptedFieldMixin, este script re-cifrará")
        print("automáticamente todos los campos marcados como cifrados.")
        print()
        print("Campos pendientes de cifrado:")
        print("  - users.full_name")
        print("  - users.email (si se decide cifrar)")
        print()

    await engine.dispose()

    print(f"{'='*60}")
    print("RESULTADO DE LA ROTACIÓN")
    print(f"{'='*60}")
    print(f"  Usuarios procesados: {stats['users_processed']}")
    print(f"  Usuarios omitidos:   {stats['users_skipped']}")
    print(f"  Errores:             {stats['errors']}")
    print(f"  Fin: {datetime.now().isoformat()}")
    print(f"{'='*60}")

    if stats["errors"] > 0:
        print("\nADVERTENCIA: Hubo errores. Revisa los logs antes de actualizar ENCRYPTION_KEY.")
        sys.exit(1)
    else:
        print("\nRotación completada. Ahora actualiza ENCRYPTION_KEY en GitHub Actions Secrets.")
        print("Comando: gh secret set ENCRYPTION_KEY --body \"$NEW_ENCRYPTION_KEY\"")


if __name__ == "__main__":
    asyncio.run(rotate_keys())
