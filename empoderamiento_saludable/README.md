# Empoderamiento Saludable

**Plataforma de autogestión de diabetes con interoperabilidad FHIR R4**

---

## Funcionalidades Principales

### 1. Autogestión de Glucosa
- Registro de lecturas de glucosa (capilar, CGM, laboratorio) via API REST
- Clasificación automática de alertas: `critical` (<54 mg/dL), `warning` (<70 o >180 mg/dL), `normal` (70-180 mg/dL), `critical_high` (>250 mg/dL)
- Historial de hasta 500 lecturas con paginación y filtros por fecha
- Integración con dispositivos CGM: Dexcom G6/G7, FreeStyle Libre 1/2/3, Medtronic Guardian
- Streaming en tiempo real via WebSocket (`/api/v1/ws/glucose/{token}`)
- Visualización con gráficos Recharts (bandas de referencia para zonas normal/advertencia/crítica)

### 2. Predicción ML
- Modelo `GradientBoostingRegressor` de scikit-learn con normalización de valores
- Predicción de glucosa 30/60/120 minutos adelante
- Cálculo de tendencias (7/14/30 días)
- Estimación de HbA1c: `(avg_glucose + 109.3) / 30.6`
- Cálculo de TIR (Time In Range): % de lecturas en 70-180 mg/dL

### 3. Interoperabilidad FHIR R4
- CRUD completo de recursos FHIR: Patient, Observation, MedicationRequest, Device, DeviceUseStatement
- `$everything` operation para exportar todos los recursos de un paciente
- Mapeo automático HL7 v2 → FHIR R4 (parsing de segmentos MSH/PID/OBX/OBR)
- Cliente FHIR asincrónico con soporte para read, search, create, update, **delete** y operaciones
- Recurso builder para construir recursos FHIR desde modelos internos

### 4. IA Clínica (Claude Sonnet 4)
- RAG clínico: prompts PII-free con 8 clinical rules + diabetes guidelines
- Clasificación de alertas en tiempo real (critical/warning/normal)
- Recomendaciones personalizadas basadas en tendencias
- Disclaimer médico obligatorio en todas las respuestas

### 5. SMART on FHIR OAuth2
- Authorization endpoint con launch context (patient, encounter, practitioner)
- Token exchange con id_token validation
- JWKS endpoint para validación de claves
- Scope support: `patient/*.read`, `launch/patient`, `launch/encounter`

### 6. Seguridad y Compliance
- **Cifrado AES-256** para campos sensibles (PII, tokens)
- **JWT** con access token (30 min) + refresh token (7 días)
- **Rate limiting** con slowapi: register 5/min, token 10/min, glucose 120/min, ai 20/min
- **Headers de seguridad**: CSP, HSTS, X-Frame-Options, X-Content-Type-Options
- **Auditoría**: cada request HTTP logged con SHA-256 body hash (PII masked), user_id, IP, user-agent, recurso/acción
- **2FA TOTP** con código QR (base64), backup codes, disable
- **API keys** generadas con prefijo `emp_`

### 7. Habeas Data (Ley 1581 - Colombia)
- Modelo `Consent` con 4 tipos: `habeas_data`, `treatment_data`, `third_party_sharing`, `marketing`
- Consentimiento obligatorio requerido en registro
- Modelo `AuditLog` con tracking completo de accesos
- 5 endpoints: policy, grant, revoke, me, audit/me

### 8. Notificaciones Push
- Service Worker + PWA manifest con shortcuts
- 8 tipos de notificación: critical_glucose, daily_reminder, medication_reminder, weekly_report, care_plan_update, ai_insights, prediction_alert, glucose_out_of_range
- Intervalos configurables (30-480 min)
- Registro/deregistro de suscripciones push

### 9. Integraciones de Salud
- **Apple Health**: OAuth2 connect/sync/disconnect con HealthKit HKQuantityTypeIdentifierBloodGlucose
- **Google Fit**: OAuth2 connect/sync/disconnect con fitness.blood_glucose scopes
- Importación masiva de lecturas de glucosa

### 10. Seguridad Panel
- Auditoría de headers de seguridad (score 0-100)
- Verificador de fortaleza de contraseñas (score + feedback)
- Gestión de sesiones activas (list, revoke)
- Historial de logins (últimos 50)
- API key generation

---

## Arquitectura

```
empoderamiento_saludable/
├── app/
│   ├── api/v1/
│   │   └── endpoints/          # 14 routers: auth, patients, observations, ai_insights,
│   │                            # ml_predictions, fhir_patients, fhir_observations,
│   │                            # cgm_ingestion, hl7_adapter, consent, notifications,
│   │                            # websocket, health_integrations, two_factor, security
│   ├── core/
│   │   ├── config.py           # pydantic-settings con 20+ variables de entorno
│   │   ├── security.py         # hash, JWT create/decode, AES encrypt/decrypt
│   │   ├── deps.py             # get_db, get_current_user, get_current_active_user
│   │   └── logging.py          # structlog con output JSON
│   ├── db/
│   │   ├── session.py          # SQLAlchemy async engine, AsyncSessionLocal
│   │   └── migrations/          # Alembic migrations (offline + async)
│   ├── middleware/
│   │   ├── audit.py            # BaseHTTPMiddleware, logs every request
│   │   └── rate_limit.py        # slowapi con límites por endpoint
│   ├── models/                 # SQLAlchemy models: User, GlucoseObservation,
│   │                            # Medication, Patient, Consent, AuditLog
│   ├── repositories/           # UserRepository, GlucoseRepository,
│   │                            # ConsentRepository, AuditLogRepository
│   ├── schemas/               # Pydantic models: user, glucose, consent, cgm
│   └── services/
│       ├── fhir/               # FHIRClient, HL7 adapter, SMART backend,
│       │                        # resource builder, CGM device mapper
│       ├── ai/                 # GlucosePredictor, ClinicalAnalyzer
│       └── repositories/
├── main.py                    # App factory con CORS, audit middleware, rate limiting
├── alembic.ini
├── requirements.txt
└── pytest.ini
```

---

## Modelos de Base de Datos

### User
| Campo | Tipo | Notas |
|-------|------|-------|
| id | String(36) PK | UUID |
| email | String(255) UNIQUE | indexado |
| hashed_password | String(255) | bcrypt |
| full_name | String(255) | |
| fhir_patient_id | String(255) | indexado |
| is_active | Boolean | default True |
| is_superuser | Boolean | default False |
| created_at | DateTime TZ | server_default |
| updated_at | DateTime TZ | onupdate |

Relaciones: glucose_observations (1:N), medications (1:N), consents (1:N)

### GlucoseObservation
| Campo | Tipo | Notas |
|-------|------|-------|
| id | String(36) PK | UUID |
| user_id | String(36) FK→users | CASCADE |
| fhir_observation_id | String(255) | indexado |
| value | Float | mg/dL |
| unit | String(20) | default mg/dL |
| effective_datetime | DateTime TZ | |
| observation_type | String(50) | capillary/cgm/laboratory |
| meal_context | String(50) | fasting/preprandial/postprandial/bedtime |
| loinc_code | String(20) | ej. 14743-9 |
| alert_level | String(20) | normal/warning/critical |
| created_at | DateTime TZ | |

Índice compuesto: `(user_id, effective_datetime)`

### Medication
| Campo | Tipo | Notas |
|-------|------|-------|
| id | String(36) PK | UUID |
| user_id | String(36) FK→users | CASCADE |
| fhir_medication_request_id | String(255) | indexado |
| name | String(255) | |
| code | String(50) | RxNorm |
| dosage | String(100) | |
| frequency | String(100) | |
| is_active | Boolean | default True |
| is_insulin | Boolean | default False |

### Consent
| Campo | Tipo | Notas |
|-------|------|-------|
| id | String(36) PK | UUID |
| user_id | String(36) FK→users | CASCADE, indexado |
| consent_type | String(50) | habeas_data/treatment_data/third_party_sharing/marketing |
| status | String(20) | granted/denied/revoked/expired |
| version | String(20) | |
| ip_address | String(45) | IPv4/IPv6 |
| user_agent | String(512) | |
| policy_url | String(500) | |
| consent_text | Text | |
| granted_at | DateTime TZ | |
| revoked_at | DateTime TZ | |
| expires_at | DateTime TZ | |

### AuditLog
| Campo | Tipo | Notas |
|-------|------|-------|
| id | String(36) PK | UUID |
| user_id | String(36) | nullable, indexado |
| action | String(100) | indexado |
| resource_type | String(50) | indexado |
| resource_id | String(255) | |
| ip_address | String(45) | |
| user_agent | String(512) | |
| request_method | String(10) | |
| request_path | String(500) | |
| request_body_hash | String(64) | SHA-256 (PII masked) |
| response_status | Integer | |
| metadata_json | Text | |
| created_at | DateTime TZ | indexado |

### Patient (FHIR local mirror)
| Campo | Tipo | Notas |
|-------|------|-------|
| id | String(64) PK | FHIR id |
| identifier_value | String(128) UNIQUE | MRN/OID |
| family_name | String(128) | |
| given_name | String(128) | |
| gender | String(20) | male/female/other/unknown |
| birth_date | Date | |
| diabetes_type | String(50) | type_1/type_2/prediabetes |
| created_at | DateTime TZ | |
| updated_at | DateTime TZ | |

---

## API Endpoints

### Auth
| Método | Path | Descripción |
|--------|------|-------------|
| POST | `/api/v1/auth/register` | Registrar usuario |
| POST | `/api/v1/auth/token` | Login OAuth2 (form-data) |
| POST | `/api/v1/auth/refresh` | Refrescar access token |
| GET | `/api/v1/auth/me` | Usuario actual |

### Observations (Glucosa)
| Método | Path | Descripción |
|--------|------|-------------|
| POST | `/api/v1/observations/` | Crear lectura |
| GET | `/api/v1/observations/history` | Historial (limit, before) |
| GET | `/api/v1/observations/alerts/latest` | Última alerta |

### ML Predictions
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/api/v1/ml/predict?horizon_minutes=30` | Predicción |
| GET | `/api/v1/ml/trends?days=7` | Tendencias |

### AI Insights
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/api/v1/ai/summary` | Resumen clínico |
| POST | `/api/v1/ai/insights` | Consulta RAG (body: `{"query": "..."}`) |

### FHIR Patient
| Método | Path | Descripción |
|--------|------|-------------|
| POST | `/api/v1/fhir/Patient` | Crear y linking |
| GET | `/api/v1/fhir/Patient/{id}` | Leer |
| GET | `/api/v1/fhir/Patient/{id}/` | $everything |
| PUT | `/api/v1/fhir/Patient/{id}` | Actualizar |
| DELETE | `/api/v1/fhir/Patient/{id}` | Eliminar |

### FHIR Observation
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/api/v1/fhir/Observation?patient=X` | Buscar |

### CGM Ingestion
| Método | Path | Descripción |
|--------|------|-------------|
| POST | `/api/v1/cgm/upload` | Batch upload (body: source, device_id, readings) |
| POST | `/api/v1/cgm/device/register/{device_id}/{source}` | Registrar dispositivo |
| GET | `/api/v1/cgm/devices` | Listar dispositivos |

### HL7 Adapter
| Método | Path | Descripción |
|--------|------|-------------|
| POST | `/api/v1/hl7/convert` | Convertir mensaje HL7 v2 |
| POST | `/api/v1/hl7/convert/batch` | Batch convert |

### Consent (Habeas Data)
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/api/v1/consent/policy` | Política habeas data |
| POST | `/api/v1/consent/grant` | Otorgar consentimiento |
| POST | `/api/v1/consent/revoke` | Revocar |
| GET | `/api/v1/consent/me` | Consentimientos del usuario |
| GET | `/api/v1/consent/audit/me` | Log de auditoría personal |

### Notifications
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/api/v1/notifications/preferences` | Preferencias |
| PATCH | `/api/v1/notifications/preferences` | Actualizar |
| POST | `/api/v1/notifications/push/register` | Registrar push |
| DELETE | `/api/v1/notifications/push/unregister` | Eliminar push |
| POST | `/api/v1/notifications/test` | Notificación de prueba |

### WebSocket
| Método | Path | Descripción |
|--------|------|-------------|
| WS | `/api/v1/ws/glucose/{token}` | Streaming glucose real-time |
| GET | `/api/v1/ws/status` | Estado del servicio |

### Health Integrations
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/api/v1/health-integrations/apple-health/status` | Estado Apple Health |
| POST | `/api/v1/health-integrations/apple-health/connect` | Conectar |
| DELETE | `/api/v1/health-integrations/apple-health/disconnect` | Desconectar |
| GET | `/api/v1/health-integrations/google-fit/status` | Estado Google Fit |
| POST | `/api/v1/health-integrations/google-fit/connect` | Conectar |
| DELETE | `/api/v1/health-integrations/google-fit/disconnect` | Desconectar |
| POST | `/api/v1/health-integrations/import` | Importar lecturas |

### 2FA
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/api/v1/auth/2fa/status` | Estado 2FA |
| POST | `/api/v1/auth/2fa/totp/setup` | Configurar TOTP |
| POST | `/api/v1/auth/2fa/totp/verify` | Verificar código |
| POST | `/api/v1/auth/2fa/totp/disable` | Deshabilitar |
| POST | `/api/v1/auth/2fa/backup-codes/generate` | Generar backup codes |

### Security
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/api/v1/security/headers` | Auditoría de headers |
| GET | `/api/v1/security/password-strength?password=X` | Fortaleza |
| GET | `/api/v1/security/active-sessions` | Sesiones activas |
| DELETE | `/api/v1/security/sessions/{id}` | Revocar sesión |
| POST | `/api/v1/security/generate-api-key` | Generar API key |
| GET | `/api/v1/security/login-history` | Historial logins |
| GET | `/api/v1/security/audit-summary` | Resumen auditoría |

### SMART on FHIR
| Método | Path | Descripción |
|--------|------|-------------|
| GET | `/.well-known/smart-configuration` | SMART config |
| GET | `/auth/authorize` | Authorization URL |
| POST | `/auth/token` | Token exchange |

---

## Variables de Entorno

| Variable | Default | Descripción |
|----------|---------|-------------|
| `DATABASE_URL` | postgresql+asyncpg://... | Connection string |
| `SECRET_KEY` | change-me | Para JWT signing |
| `ENCRYPTION_KEY` | change-this-32-byte-key-here!! | AES-256 key |
| `JWT_SECRET` | | Override para JWT |
| `DEBUG` | false | Echo SQL + logs |
| `APP_ENV` | development | Entorno |
| `REDIS_URL` | redis://localhost:6379/0 | Redis cache |
| `FHIR_SERVER_URL` | http://localhost:8080/fhir | HAPI FHIR server |
| `FHIR_AUTH_SERVER_URL` | http://localhost:8080/auth | Auth server |
| `ANTHROPIC_API_KEY` | | Claude API key |
| `ANTHROPIC_MODEL` | claude-sonnet-4-20250514 | Modelo Claude |
| `APPLE_PRIVATE_KEY_PATH` | | Path a key.p8 para Apple Health |
| `PORT` | 8000 | Puerto uvicorn |

---

## Migraciones Alembic

```bash
# Generar migración automática
alembic revision --autogenerate -m "initial migration"

# Aplicar migraciones
alembic upgrade head

# Rollback
alembic downgrade -1

# Estado
alembic current
alembic history
```

El `env.py` soporta ambos modos:
- **Offline**: `DATABASE_URL=sqlite+aiosqlite:///./dev.db alembic upgrade head`
- **Online**: `DATABASE_URL=postgresql+asyncpg://... alembic upgrade head`

Modelos incluidos: `User`, `GlucoseObservation`, `Medication`, `Patient`, `Consent`, `AuditLog`

---

## Testing

```bash
# Full suite
pytest tests -v --cov=app

# Solo unit tests
pytest tests/unit -v

# Solo integration tests
pytest tests/integration -v

# Coverage report
pytest tests --cov=app --cov-report=html
```

- **120 tests passing**, 4 skipped (requieren FHIR server externo)
- Fixtures: session-scoped con manual asyncio event loop
- Base URL para tests: `sqlite+aiosqlite:///./test_empoderamiento.db`

---

## Deployment

### Docker
```bash
docker-compose up -d
```

### Kubernetes
```bash
kubectl apply -f kubernetes/
kubectl rollout status deployment/api
```

### GitHub Actions
- CI: build → test → lint → Trivy scan
- Build & push Docker image
- SSH deploy a producción

---

## Swagger Docs

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`