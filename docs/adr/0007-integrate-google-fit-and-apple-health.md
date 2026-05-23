# 7. Integración nativa con Google Fit y Apple Health mediante background tasks

Date: 2026-05-14

## Status
Aceptado

## Context
Los pacientes pueden registrar sus niveles de glucosa de forma manual, pero para ofrecer una experiencia automatizada y "sin fricción", se debe aprovechar que los dispositivos y medidores continuos de glucosa (CGMs) nativamente se sincronizan con las plataformas de los sistemas operativos móviles más grandes: Google Fit (Android) y Apple Health (iOS).

## Decision
Se decidió implementar **módulos de integración Oauth2/API para Google Fit y Apple Health**, utilizando `BackgroundTasks` de FastAPI para manejar la sincronización de los datos (lecturas, metadatos) en segundo plano sin interrumpir la experiencia web del usuario.

## Consequences
- **Positivas:**
  - El usuario no tiene que cargar manualmente sus datos, evitando errores de digitación y mejorando masivamente el volumen de datos de salud recolectado para nuestras predicciones AI.
  - Al delegar la sincronización en background tasks (ej. `sync_google_fit_data`), el backend retorna un éxito instantáneo (`200 OK`) al frontend y procesa las peticiones externas asíncronamente en un hilo o bucle separado.
- **Negativas:**
  - Complejidad para administrar las credenciales temporales (`refresh_tokens` y `access_tokens`) por usuario de Google y Apple en la base de datos.
  - La necesidad de manejar cuotas de API de terceros y posibles latencias imprevistas (por ello el uso obligatorio de tareas asíncronas de segundo plano).
