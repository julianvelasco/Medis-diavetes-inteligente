# 3. Uso de PostgreSQL y SQLAlchemy asíncrono para la Base de Datos Relacional

Date: 2026-05-14

## Status
Aceptado

## Context
El sistema maneja datos transaccionales de los usuarios, configuraciones, credenciales de integración de salud y metadatos de sincronización de plataformas como Google Fit y Apple Health. Se necesita una base de datos segura, probada, y escalable que garantice consistencia (ACID).

## Decision
Se ha decidido usar **PostgreSQL** como motor de base de datos relacional y **SQLAlchemy** (con extensión asíncrona `asyncpg`) como ORM.

## Consequences
- **Positivas:**
  - Robustez y seguridad garantizada por PostgreSQL para datos relacionales.
  - El ORM asíncrono permite que las operaciones de la base de datos no bloqueen el bucle de eventos del backend, sacando máximo provecho a FastAPI.
  - SQLAlchemy abstrae la complejidad de las consultas SQL directas y aporta migraciones organizadas mediante Alembic (en caso de utilizarse).
- **Negativas:**
  - Configurar las sesiones asíncronas (`AsyncSessionLocal`) suele ser más verboso y propenso a errores sutiles en los flujos asíncronos en comparación a su contraparte sincrónica.
