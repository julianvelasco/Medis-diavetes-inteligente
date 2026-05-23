# 1. Uso de FastAPI para el Backend

Date: 2026-05-14

## Status
Aceptado

## Context
Necesitamos construir un backend robusto, escalable y con capacidad para procesar una gran cantidad de peticiones concurrentes, incluyendo WebSockets para la transmisión de datos en tiempo real (ej. lecturas de glucosa). Además, se requiere un esquema sólido de validación de datos (entradas y salidas) debido a que trataremos con información médica (FHIR y salud del paciente).

## Decision
Se ha decidido utilizar **FastAPI** como el framework principal para el desarrollo del backend en Python.

## Consequences
- **Positivas:**
  - Alto rendimiento gracias a su naturaleza asíncrona basada en `Starlette` y `Pydantic`.
  - Validación automática de datos mediante Pydantic y tipado fuerte de Python, lo que reduce la cantidad de errores en tiempo de ejecución.
  - Generación automática de documentación interactiva (Swagger UI y ReDoc) que facilita el desarrollo del frontend y las integraciones con APIs externas.
  - Soporte nativo y sencillo para WebSockets, crítico para la funcionalidad de streaming de glucosa en tiempo real del proyecto.
- **Negativas:**
  - Requiere que los desarrolladores estén familiarizados con el uso de asincronía en Python (`async`/`await`), lo que puede representar una pequeña curva de aprendizaje si provienen de frameworks sincrónicos tradicionales.
