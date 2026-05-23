# 4. Uso de WebSockets para el monitoreo de glucosa en tiempo real

Date: 2026-05-14

## Status
Aceptado

## Context
La plataforma necesita mostrar a los usuarios sus niveles de glucosa en el momento exacto en que los sensores envían nuevas lecturas. Usar HTTP Polling tradicional para solicitar constantemente "nuevos datos" generaría sobrecarga innecesaria en el backend y latencia para el usuario.

## Decision
Se ha decidido implementar la comunicación bidireccional cliente-servidor para la transmisión de las lecturas y predicciones de glucosa usando el protocolo **WebSocket**.

## Consequences
- **Positivas:**
  - Menor latencia: Los datos empujados desde el servidor se reflejan en el frontend en milisegundos.
  - Eficiencia en la red: Reducción del overhead HTTP ya que la conexión se establece una sola vez y se mantiene abierta.
  - Soporte fácil en el frontend mediante el uso del hook personalizado `useGlucoseWebSocket.ts` (desarrollado para gestionar la conexión en React).
- **Negativas:**
  - La arquitectura y escalamiento se vuelve más complejo, dado que hay que mantener el estado de las conexiones abiertas en los servidores o utilizar un gestor como Redis Pub/Sub para múltiples instancias de la API.
  - Mayor complejidad en el manejo de desconexiones y reintentos (que han sido abstraídos en el lado del cliente, pero deben tenerse en cuenta).
