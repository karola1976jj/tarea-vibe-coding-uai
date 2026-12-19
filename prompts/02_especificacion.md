---
version: "1.0"
fecha: 2026-12-19
autor: Carola (con Claude Code)
---

# 02 · Especificación

Prompt de desarrollo: convierte `docs/brief.md` en una especificación técnica que el agente de código puede implementar. Se usó para definir los endpoints del backend.

```prompt id=especificacion
Actúa como arquitecto de software. Lee el brief de producto que viene en <brief> y produce una especificación técnica para un MVP que se construye en 6 días con FastAPI, React, Expo y Cloud Run.

Entrega SOLO un JSON válido con esta forma:
{
  "endpoints": [{"metodo": "GET|POST", "ruta": "/api/...", "proposito": "...", "entrada": {...}, "salida": {...}}],
  "modelos_de_datos": [{"nombre": "...", "campos": {"campo": "tipo"}}],
  "pantallas": [{"nombre": "...", "endpoints_que_usa": ["..."], "estados": ["vacio", "cargando", "error", "..."]}],
  "riesgos": [{"riesgo": "...", "mitigacion": "..."}],
  "fuera_de_alcance": ["..."]
}

Reglas: no más de 8 endpoints; toda acción de escritura del agente debe tener un endpoint de confirmación separado; ningún secreto en el código; cada pantalla debe declarar sus estados vacío, cargando y error.
```

## Resultado usado (resumen)

| Método | Ruta | Propósito |
|---|---|---|
| GET | `/api/health` | Estado del servicio |
| POST | `/api/chat` | Pregunta RAG con citas (JSON) |
| POST | `/api/chat/stream` | Pregunta RAG en streaming (SSE) |
| POST | `/api/diagnostico` | Diagnóstico por foto |
| POST | `/api/agente` | Turno del agente de riegos |
| POST | `/api/agente/confirmar` | Aprobar o rechazar una escritura pendiente |
| GET | `/api/riegos` | Historial de riegos de la sesión |
| GET | `/api/guias` | Lista de las 15 guías |
