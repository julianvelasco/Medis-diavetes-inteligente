# Gestión de Secretos — Empoderamiento Saludable

## Principios

1. **Ningún secreto en el repositorio** — ni en `.env`, ni en YAML, ni en código
2. **Secretos inyectados en tiempo de ejecución** — desde GitHub Actions Secrets o variables de entorno del servidor
3. **Rotación documentada** — procedimiento claro para rotar cada secreto sin downtime
4. **Validación en arranque** — la app falla explícitamente si un secreto crítico usa el valor por defecto en `APP_ENV=production`
5. **Revocación inmediata** — los tokens JWT se invalidan en Redis al hacer logout

---

## Inventario de Secretos

| Variable | Descripción | Longitud mínima | Rotación recomendada |
|---|---|---|---|
| `JWT_SECRET` / `SECRET_KEY` | Firma de tokens JWT | 32 chars | Cada 90 días |
| `ENCRYPTION_KEY` | Cifrado AES de campos PII | Exactamente 32 chars | Cada 180 días* |
| `ANTHROPIC_API_KEY` | API key de Claude Anthropic | — | Al comprometer |
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL | 16 chars | Cada 180 días |
| `VAPID_PRIVATE_KEY` | Clave privada para Web Push | — | Al comprometer |
| `VAPID_PUBLIC_KEY` | Clave pública para Web Push | — | Con VAPID_PRIVATE_KEY |
| `DEPLOY_SSH_KEY` | Clave SSH para deploy (CI/CD) | — | Cada 365 días |

*La rotación de `ENCRYPTION_KEY` requiere re-cifrar todos los datos en BD. Ver procedimiento abajo.

---

## Generación de Secretos

```bash
# JWT_SECRET / SECRET_KEY (64 hex chars = 32 bytes de entropía)
openssl rand -hex 32

# ENCRYPTION_KEY (exactamente 32 caracteres ASCII imprimibles)
python3 -c "
import secrets, string
chars = string.ascii_letters + string.digits + '!@#\$%^&*'
print(''.join(secrets.choice(chars) for _ in range(32)))
"

# POSTGRES_PASSWORD
openssl rand -hex 16

# VAPID keys para Web Push
pip install py-vapid
python3 -c "
from py_vapid import Vapid
v = Vapid()
v.generate_keys()
print('VAPID_PRIVATE_KEY=' + v.private_key.decode())
print('VAPID_PUBLIC_KEY=' + v.public_key.decode())
"
```

---

## Configuración en GitHub Actions

Ir a: **Settings → Secrets and variables → Actions → New repository secret**

| Secret | Cómo generarlo |
|---|---|
| `JWT_SECRET` | `openssl rand -hex 32` |
| `ENCRYPTION_KEY` | Script Python de arriba (32 chars exactos) |
| `ANTHROPIC_API_KEY` | https://console.anthropic.com/settings/keys |
| `POSTGRES_PASSWORD` | `openssl rand -hex 16` |
| `VAPID_PRIVATE_KEY` | Script py-vapid de arriba |
| `VAPID_PUBLIC_KEY` | Script py-vapid de arriba |
| `DEPLOY_HOST` | IP o dominio del servidor de producción |
| `DEPLOY_USER` | Usuario SSH del servidor |
| `DEPLOY_SSH_KEY` | Contenido completo de `~/.ssh/id_ed25519` |
| `SLACK_WEBHOOK_URL` | https://api.slack.com/messaging/webhooks |

---

## Rotación de Secretos

### JWT_SECRET (sin downtime)

```bash
# 1. Generar nuevo secreto
NEW_SECRET=$(openssl rand -hex 32)

# 2. Actualizar en GitHub Actions Secrets
gh secret set JWT_SECRET --body "$NEW_SECRET"
gh secret set SECRET_KEY --body "$NEW_SECRET"

# 3. Re-deploy (los tokens existentes expiran en 30 min naturalmente)
# No hay downtime — los usuarios solo necesitan re-login al expirar su token
```

### POSTGRES_PASSWORD (requiere coordinación)

```bash
# 1. Generar nueva contraseña
NEW_PASS=$(openssl rand -hex 16)

# 2. Actualizar en PostgreSQL PRIMERO
kubectl exec -n empoderamiento deploy/postgres -- \
  psql -U postgres -c "ALTER USER postgres PASSWORD '$NEW_PASS';"

# 3. Actualizar secret en GitHub Actions
gh secret set POSTGRES_PASSWORD --body "$NEW_PASS"

# 4. Re-deploy para que la API use la nueva contraseña
# El docker-compose/kubernetes tomará el nuevo valor en el próximo deploy
```

### ENCRYPTION_KEY (procedimiento crítico — requiere re-cifrado)

> ⚠️ **ATENCIÓN**: Rotar `ENCRYPTION_KEY` sin re-cifrar los datos existentes
> hará que todos los campos cifrados sean ilegibles. Sigue este procedimiento exactamente.

```bash
# 1. Generar nueva clave
NEW_KEY=$(python3 -c "
import secrets, string
chars = string.ascii_letters + string.digits + '!@#\$%^&*'
print(''.join(secrets.choice(chars) for _ in range(32)))
")

# 2. Ejecutar script de re-cifrado (re-encripta con clave vieja → nueva)
# Requiere OLD_ENCRYPTION_KEY y NEW_ENCRYPTION_KEY como variables de entorno
OLD_ENCRYPTION_KEY="<clave actual>" \
NEW_ENCRYPTION_KEY="$NEW_KEY" \
python3 scripts/rotate_encryption_key.py

# 3. Verificar que el re-cifrado fue exitoso
# El script imprime un reporte de registros procesados

# 4. Actualizar en GitHub Actions
gh secret set ENCRYPTION_KEY --body "$NEW_KEY"

# 5. Re-deploy
```

### ANTHROPIC_API_KEY (inmediato)

```bash
# 1. Generar nueva key en https://console.anthropic.com/settings/keys
# 2. Revocar la key comprometida en el mismo panel
# 3. Actualizar en GitHub Actions
gh secret set ANTHROPIC_API_KEY --body "sk-ant-api03-nueva-key"
# 4. Re-deploy
```

---

## Validación de Arranque

La aplicación valida los secretos al arrancar en `APP_ENV=production`.
Si algún secreto usa un valor por defecto inseguro, el proceso termina con:

```
============================================================
ERROR CRÍTICO DE CONFIGURACIÓN — ARRANQUE BLOQUEADO
============================================================
  1. SECRET_KEY usa un valor por defecto inseguro.
     Genera uno con: openssl rand -hex 32
  2. ENCRYPTION_KEY tiene 15 caracteres. Debe tener exactamente 32.
============================================================
```

---

## Verificación de Secretos en Producción

```bash
# Verificar que los secretos están configurados en GitHub Actions
gh secret list

# Verificar que la app arranca correctamente con los secretos
curl https://empoderamientosaludable.com/health

# Verificar que Redis está almacenando tokens (revocación funcional)
kubectl exec -n empoderamiento deploy/redis -- \
  redis-cli keys "access:token:*" | wc -l
```

---

## Qué NUNCA hacer

- ❌ Commitear `.env` con valores reales al repositorio
- ❌ Hardcodear secretos en código fuente
- ❌ Compartir secretos por Slack, email o WhatsApp
- ❌ Usar el mismo secreto en desarrollo y producción
- ❌ Rotar `ENCRYPTION_KEY` sin ejecutar el script de re-cifrado primero
- ❌ Dejar `SECRET_KEY=change-me` en producción
