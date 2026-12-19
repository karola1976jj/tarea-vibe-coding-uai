# Evaluaciones

| Archivo | Qué mide | Meta |
|---|---|---|
| `preguntas_rag.csv` | 10 preguntas con respuesta esperada, guía que debe citarse y palabras clave | ≥ 8/10 |
| `casos_agente.json` | 12 casos del agente: confirmación, rechazo, memoria, inyección, fuera de tema | ≥ 9/12 |
| `resultados/` | Salida JSON de cada corrida (evidencia) | — |

## Cómo correrlas

```bash
cd backend && pip install -r requirements-dev.txt && cd ..

# Sin API (gratis): ¿la guía esperada aparece entre los 5 fragmentos recuperados?
python eval/run_rag_eval.py --solo-recuperacion

# Con el modelo real (necesita ANTHROPIC_API_KEY en el entorno, nunca en un archivo)
python eval/run_rag_eval.py
python eval/run_agent_eval.py
```

## Resultados

| Fecha | Prueba | Resultado | Notas |
|---|---|---|---|
| 2026-12-19 | RAG, solo recuperación (BM25, sin embeddings) | 10/10 en top-5 y top-3 | Corrida local sin API |
| pendiente | RAG completo con Opus 5.5 | — | Requiere la clave de API |
| pendiente | Agente, 12 casos | — | Requiere la clave de API |
