# 6. Uso de OAuth2 y JWT para Autenticación

Date: 2026-05-14

## Status
Aceptado

## Context
Se requiere un mecanismo de autenticación para asegurar que solo los usuarios autorizados tengan acceso a la plataforma (dashboards y API de pacientes), así como asegurar las rutas expuestas por el backend construido en FastAPI. Dado que existe un backend y un frontend separados (React/Next.js y FastAPI), no es ideal depender de autenticación estricta basada en sesiones almacenadas en el servidor para evitar problemas de escalabilidad.

## Decision
Se ha optado por implementar **OAuth2 con "Password Bearer" y JSON Web Tokens (JWT)** como mecanismo central de autenticación y autorización.

## Consequences
- **Positivas:**
  - Arquitectura "Stateless" (sin estado), permitiendo que el servidor FastAPI corrobore las peticiones rápidamente sin consultar recurrentemente a la base de datos (con excepción de procesos de revocación de tokens mediante Redis).
  - Fácil integración con Next.js y almacenamiento seguro del token en el lado del cliente (ej. cookies HttpOnly o Secure).
  - Soporte nativo para flujos OAuth2 en la documentación generada automáticamente por Swagger UI en FastAPI.
- **Negativas:**
  - El token no se puede invalidar de forma automática sin implementar listas negras ("blacklists") en bases de datos rápidas como Redis, lo que agrega un pequeño componente extra de infraestructura a administrar.
