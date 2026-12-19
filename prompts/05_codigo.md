---
version: "1.0"
fecha: 2026-12-19
autor: Carola (con Claude Code)
---

# 05 · Código

Prompt de arranque para el agente de código (Claude Code), basado en el que sugiere el enunciado.

```prompt id=codigo
Lee docs/brief.md, docs/modelo.md y prompts/README.md. Propón y ejecuta el plan de trabajo con una rama y un pull request por cada cambio.

Reglas:
- Nunca escribas claves en archivos. Lee los secretos desde variables de entorno que Cloud Run inyecta desde Secret Manager por nombre (ANTHROPIC_API_KEY, REDIS_URL).
- El backend es Python 3.12 con FastAPI. Los prompts se cargan desde prompts/ con backend/app/prompts.py; no copies su texto en el código.
- Toda herramienta de escritura del agente se ejecuta solo después de POST /api/agente/confirmar con aprobar=true.
- Cada PR debe pasar ruff y pytest en CI. Agrega tests para cada endpoint nuevo usando un cliente de LLM falso, sin llamar a la API real.
- Al terminar cada PR, resume qué cambiaste y qué debe revisar una persona.

Entrega por PR: {"rama": "...", "titulo": "...", "archivos": ["..."], "pruebas": ["..."], "revisar": ["..."]}
```
