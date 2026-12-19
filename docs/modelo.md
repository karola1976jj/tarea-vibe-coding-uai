# Elección de modelo · HojaViva

> Versión 1.0 · 19 de diciembre de 2026. Precios de la API de Anthropic (primera parte) vigentes a esta fecha, en USD por millón de tokens.

## Candidatos

| Modelo | ID | Entrada $/1M | Salida $/1M | Visión | Salida estructurada | Tools |
|---|---|---|---|---|---|---|
| Claude Opus 5.5 | `claude-opus-5-5` | 4,00 | 20,00 | Sí | Sí | Sí |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | 2,00 | 10,00 | Sí | Sí | Sí |
| Claude Haiku 5.5 | `claude-haiku-5-5` | 0,10 | 0,50 | Sí | Sí | Sí |

## Criterios

1. **Calidad.** El diagnóstico por foto y el agente con confirmación son las partes más delicadas: un diagnóstico errado puede matar la planta y una escritura sin confirmar rompe la regla principal del agente. Aquí conviene el modelo más capaz.
2. **Latencia.** El chat responde en streaming, así que lo que importa es el tiempo a la primera palabra. Usamos `effort: "low"` en el chat y `"medium"` en el diagnóstico para mantenerlo bajo.
3. **Costo.** Estimación por conversación típica (ver tabla). El evaluador corre en cada respuesta del agente, por eso usa el modelo más barato.

### Costo estimado por interacción

Supuestos: chat RAG con ~2.500 tokens de entrada (system + 5 fragmentos + pregunta) y ~350 de salida; diagnóstico con ~1.800 tokens de imagen + 1.500 de texto y ~500 de salida; evaluador con ~1.200 de entrada y ~120 de salida.

| Interacción | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|
| Pregunta RAG | USD 0,0170 | USD 0,0085 | USD 0,0004 |
| Diagnóstico por foto | USD 0,0232 | USD 0,0116 | USD 0,0006 |
| Evaluación (juez) | — | — | USD 0,0002 |

Una conversación típica (3 preguntas + 1 diagnóstico + 2 turnos de agente con evaluación) cuesta cerca de **USD 0,11 con Opus 5.5**, **USD 0,055 con Sonnet 5.5** y **USD 0,003 con Haiku 5.5**. Los números reales se miden en el tablero del día 9 (`docs/operacion.md`).

## Decisión

- **Principal: `claude-opus-5-5`** (variable `MODELO_PRINCIPAL`). Mejor calidad en visión y en seguir la regla de confirmación. Tiene el parámetro `fallbacks: "default"` activado: si el modelo rechaza una solicitud por política, la API la reintenta en otro modelo.
- **Evaluador: `claude-haiku-5-5`** (variable `MODELO_EVALUADOR`). Tarea acotada (revisar si la respuesta cita, si es segura y si respeta la confirmación) donde el modelo pequeño rinde bien por una fracción del costo.
- **Plan B por costo:** si el presupuesto no alcanza, basta con cambiar `MODELO_PRINCIPAL=claude-sonnet-5-5` en Cloud Run, sin tocar código. Se medirá la diferencia de calidad con los mismos datasets de `eval/`.

## Control de gasto

- Tope de gasto mensual configurado en la consola de Anthropic (Settings → Limits).
- `max_tokens` acotado por endpoint (chat 1.200, diagnóstico 1.500, agente 1.500, evaluador 400).
- Cloud Run con `min-instances 0`.
