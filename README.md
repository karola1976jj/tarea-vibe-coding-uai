# HojaViva 🌿

Asistente para cuidar plantas de interior. Tarea final del Certificado Profesional en AI Context & Vibe Engineering 2026 (UAI × XeraX).

- **Responde con citas** a 15 guías de cuidado escritas para el proyecto (RAG).
- **Diagnostica por foto**: subes una imagen y te dice qué le pasa a tu planta.
- **Registra tus riegos con un agente** que solo guarda algo después de que tú lo confirmas.
- **Web y móvil** con las mismas 4 pantallas y el mismo backend.

## URLs

| Qué | URL |
|---|---|
| Backend (Cloud Run) | _pendiente: se completa al desplegar con `scripts/deploy.sh`_ |
| Health | _URL del backend_ + `/api/health` |
| Web (PWA) | _pendiente (día 7)_ |
| App móvil (APK / TestFlight) | _pendiente (día 8)_ |
| Video demo | _pendiente (día 10)_ |

## Estructura

| Carpeta | Contenido |
|---|---|
| `docs/` | Brief, elección de modelo, identidad, despliegue (y luego vibe, prueba con usuarios y operación) |
| `prompts/` | Librería versionada de 6 prompts; el backend los carga desde aquí |
| `rag/guias/` | 15 guías de cuidado propias en Markdown |
| `backend/` | API FastAPI: RAG con citas, diagnóstico por foto, agente con confirmación, tests |
| `eval/` | 10 preguntas RAG, 12 casos del agente y sus scripts de evaluación |
| `assets/` | Logo, script de imágenes con IA e imágenes generadas |
| `frontend/` | Web React (día 7) |
| `mobile/` | App Expo (día 8) |

## Arquitectura

```
Web (React PWA) ─┐                         ┌─> Claude Opus 5.5 (chat, visión, agente)
                 ├─> Cloud Run: FastAPI ───┼─> Claude Haiku 5.5 (evaluador)
App (Expo) ──────┘     │   RAG híbrido     └─> Redis (Upstash): memoria de sesión y riegos
                       │   BM25 + embeddings
                       └── Secret Manager: ANTHROPIC_API_KEY, REDIS_URL
```

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/health` | Estado, modelos, número de guías y conexión a Redis |
| GET | `/api/guias` | Lista de las 15 guías |
| POST | `/api/chat` | Pregunta con respuesta estructurada y citas |
| POST | `/api/chat/stream` | Misma pregunta en streaming (SSE) |
| POST | `/api/diagnostico` | Foto (multipart `imagen`) + `nota` opcional → diagnóstico |
| POST | `/api/agente` | Turno del agente de riegos |
| POST | `/api/agente/confirmar` | Aprueba o rechaza una escritura pendiente |
| GET | `/api/riegos?session_id=` | Historial de riegos |

## Desarrollo local

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                                   # no llama a la API
export ANTHROPIC_API_KEY=...                # solo en tu terminal, nunca en un archivo
uvicorn app.main:app --reload --port 8080
```

Despliegue: ver [`docs/despliegue.md`](docs/despliegue.md).

## Qué hizo el agente y qué revisé yo

Este proyecto se construyó con **Claude Code** como agente de código.

| Parte | Hizo el agente | Revisé yo |
|---|---|---|
| Brief, prompts, modelo | Primer borrador de `docs/brief.md`, los 6 prompts y la comparación de modelos | _completar_ |
| 15 guías | Redacción de las guías | _completar_ |
| Backend y tests | Código de RAG, diagnóstico, agente, memoria y 14 tests | _completar_ |
| Evaluaciones | Datasets y scripts | _completar_ |
| CI, Docker, despliegue | Workflow, Dockerfile y `scripts/deploy.sh` | _completar_ |

## Pendientes declarados

Se actualizan a medida que avanza el plan (ver `docs/` y el informe).
