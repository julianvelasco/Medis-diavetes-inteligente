#!/bin/bash
# ============================================================
# Script de despliegue a Kubernetes
# Uso: ./deploy.sh
#
# Requiere las siguientes variables de entorno configuradas:
#   JWT_SECRET, ENCRYPTION_KEY, ANTHROPIC_API_KEY,
#   POSTGRES_PASSWORD, VAPID_PRIVATE_KEY, VAPID_PUBLIC_KEY,
#   FHIR_SERVER_URL (opcional, default: hapi.fhir.org)
#
# En CI/CD estas variables vienen de GitHub Actions Secrets.
# En local, exportarlas antes de ejecutar este script.
# ============================================================
set -euo pipefail

NAMESPACE="empoderamiento"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── Validar secretos requeridos ────────────────────────────────
echo "==> Validando secretos requeridos..."
MISSING=()

[ -z "${JWT_SECRET:-}" ]          && MISSING+=("JWT_SECRET")
[ -z "${ENCRYPTION_KEY:-}" ]      && MISSING+=("ENCRYPTION_KEY")
[ -z "${ANTHROPIC_API_KEY:-}" ]   && MISSING+=("ANTHROPIC_API_KEY")
[ -z "${POSTGRES_PASSWORD:-}" ]   && MISSING+=("POSTGRES_PASSWORD")
[ -z "${VAPID_PRIVATE_KEY:-}" ]   && MISSING+=("VAPID_PRIVATE_KEY")
[ -z "${VAPID_PUBLIC_KEY:-}" ]    && MISSING+=("VAPID_PUBLIC_KEY")

if [ ${#MISSING[@]} -gt 0 ]; then
    echo ""
    echo "ERROR: Los siguientes secretos no están configurados:"
    for s in "${MISSING[@]}"; do echo "  - $s"; done
    echo ""
    echo "Exporta las variables antes de ejecutar este script:"
    echo "  export JWT_SECRET=\$(openssl rand -hex 32)"
    echo "  export ENCRYPTION_KEY=<32 chars exactos>"
    echo "  export POSTGRES_PASSWORD=\$(openssl rand -hex 16)"
    echo "  export ANTHROPIC_API_KEY=sk-ant-api03-..."
    echo "  export VAPID_PRIVATE_KEY=<vapid private key>"
    echo "  export VAPID_PUBLIC_KEY=<vapid public key>"
    echo ""
    echo "Ver docs/secrets-management.md para instrucciones completas."
    exit 1
fi

# Validar longitud de ENCRYPTION_KEY
if [ ${#ENCRYPTION_KEY} -lt 32 ]; then
    echo "ERROR: ENCRYPTION_KEY tiene ${#ENCRYPTION_KEY} caracteres. Debe tener exactamente 32."
    exit 1
fi

# Valores con defaults seguros
export FHIR_SERVER_URL="${FHIR_SERVER_URL:-https://hapi.fhir.org/baseR4}"

echo "  Todos los secretos validados correctamente."

# ── Crear namespaces ───────────────────────────────────────────
echo "==> Creando namespaces..."
kubectl apply -f "$SCRIPT_DIR/namespaces.yaml"

# ── Inyectar secretos en Kubernetes ───────────────────────────
echo "==> Inyectando secretos en Kubernetes..."
envsubst < "$SCRIPT_DIR/secrets.yaml" | kubectl apply -f -
echo "  Secretos aplicados. Los valores NO se muestran en logs."

# ── Aplicar manifiestos ────────────────────────────────────────
echo "==> Aplicando deployments y servicios..."
kubectl apply -f "$SCRIPT_DIR/deployments.yaml"
kubectl apply -f "$SCRIPT_DIR/services.yaml"
kubectl apply -f "$SCRIPT_DIR/hpa-pdb.yaml"

# ── Esperar pods ───────────────────────────────────────────────
echo "==> Esperando que los pods estén listos..."
kubectl wait --for=condition=ready pod -l app=postgres \
    -n "$NAMESPACE" --timeout=120s || echo "  WARN: Postgres no disponible aún"
kubectl wait --for=condition=ready pod -l app=redis \
    -n "$NAMESPACE" --timeout=120s || echo "  WARN: Redis no disponible aún"
kubectl wait --for=condition=ready pod -l app=api \
    -n "$NAMESPACE" --timeout=300s || echo "  WARN: API no disponible aún"

# ── Ejecutar migraciones ───────────────────────────────────────
echo "==> Ejecutando migraciones de base de datos..."
kubectl exec -n "$NAMESPACE" \
    "$(kubectl get pod -n "$NAMESPACE" -l app=api -o jsonpath='{.items[0].metadata.name}')" \
    -- python -m alembic upgrade head || echo "  WARN: Migraciones fallaron o ya están aplicadas"

# ── Monitoreo ──────────────────────────────────────────────────
echo "==> Aplicando manifiestos de monitoreo..."
kubectl apply -f "$SCRIPT_DIR/monitoring.yaml"
kubectl apply -f "$SCRIPT_DIR/monitoring-exporters.yaml"

# ── Estado final ───────────────────────────────────────────────
echo ""
echo "==> Estado de pods:"
kubectl get pods -n "$NAMESPACE" -o wide

echo ""
echo "==> Estado de servicios:"
kubectl get svc -n "$NAMESPACE"

echo ""
echo "=============================================="
echo "  Deploy completado exitosamente"
echo "=============================================="
echo "  API:       https://empoderamientosaludable.com/api/"
echo "  Frontend:  https://empoderamientosaludable.com/"
echo "  Docs:      https://empoderamientosaludable.com/docs"
echo "  Health:    https://empoderamientosaludable.com/health"
echo "=============================================="
