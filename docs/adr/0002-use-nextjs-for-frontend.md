# 2. Uso de Next.js y React para el Frontend

Date: 2026-05-14

## Status
Aceptado

## Context
Se requiere construir una interfaz de usuario moderna, rápida y responsiva para la plataforma web. Necesitamos un enrutamiento eficiente, renderizado optimizado para los dashboards médicos (que muestran gráficas en tiempo real) y facilidad para implementar diseños complejos como "glassmorphism".

## Decision
Se ha decidido utilizar **Next.js** (basado en React) para el desarrollo del frontend de la aplicación web de Empoderamiento Saludable.

## Consequences
- **Positivas:**
  - Soporte para Server-Side Rendering (SSR) y Static Site Generation (SSG), lo que puede mejorar la carga inicial y el SEO.
  - Gestión de enrutamiento basada en el sistema de archivos (App Router) que simplifica la arquitectura.
  - Ecosistema robusto de componentes y utilidades (compatibilidad con bibliotecas como Tailwind CSS, Lucide Icons, Recharts para visualización de glucosa).
- **Negativas:**
  - Mayor complejidad en el despliegue al requerir un servidor de Node.js, frente a una SPA estática pura.
  - La curva de aprendizaje del App Router para desarrolladores acostumbrados a versiones anteriores o a React puro.
