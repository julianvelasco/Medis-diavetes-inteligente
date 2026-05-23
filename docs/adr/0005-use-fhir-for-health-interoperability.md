# 5. Uso del estándar FHIR para interoperabilidad en salud

Date: 2026-05-14

## Status
Aceptado

## Context
El proyecto "Empoderamiento Saludable" maneja información médica crítica, incluyendo lecturas de glucosa, medicamentos e historial médico. Para asegurar que la plataforma pueda comunicarse y compartir información de forma segura y estandarizada con hospitales, laboratorios, clínicas y otros ecosistemas de salud modernos, se requiere un protocolo estándar.

## Decision
Se ha decidido adoptar el estándar **FHIR (Fast Healthcare Interoperability Resources)** para la estructuración y el intercambio de los datos médicos de los pacientes.

## Consequences
- **Positivas:**
  - Garantiza alta interoperabilidad con sistemas de Historia Clínica Electrónica (EHR).
  - Estructura de datos predefinida, lo cual elimina ambigüedades sobre cómo representar una lectura de glucosa (`Observation`) o un medicamento (`MedicationRequest`).
  - Permite aprovechar librerías y servidores FHIR de código abierto (como HAPI FHIR).
- **Negativas:**
  - La curva de aprendizaje del estándar FHIR es pronunciada y los recursos suelen ser extensos, lo cual puede incrementar el tiempo inicial de desarrollo al tener que mapear modelos internos de base de datos a recursos FHIR y viceversa.
