---
version: "1.0"
fecha: 2026-12-19
autor: Carola (con Claude Code)
---

# 04 · Interfaz

Prompt de desarrollo para generar las 4 pantallas en web (React) y móvil (Expo) a partir de los design tokens de `docs/identidad.md`. Se usará el día de vibe engineering.

```prompt id=interfaz
Actúa como diseñador de producto y desarrollador frontend. Con los design tokens de <tokens> y la descripción de pantallas de <pantallas>, genera la especificación de UI de HojaViva.

Entrega SOLO un JSON válido:
{
  "pantallas": [{
    "id": "inicio|preguntar|diagnostico|riegos",
    "titulo": "...",
    "componentes": [{"tipo": "...", "props": {...}}],
    "estados": {
      "vacio": {"mensaje": "...", "accion": "..."},
      "cargando": {"mensaje": "...", "esqueleto": true},
      "error": {"mensaje": "...", "accion": "Reintentar"}
    }
  }],
  "navegacion": {"web": "barra lateral", "movil": "tabs inferiores"},
  "accesibilidad": ["..."]
}

Reglas: textos en español latinoamericano neutro con "tú"; contraste AA mínimo; botones táctiles de al menos 44 px; las citas se muestran como chips con el número y nombre de la guía; la confirmación del agente es una tarjeta con botones "Sí, guardar" y "No".
```
