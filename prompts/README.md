# Librería de prompts · HojaViva

Cada archivo tiene un encabezado YAML con `version` y `fecha`, y uno o más bloques con el formato:

````
```prompt id=nombre_del_prompt
...texto del prompt...
```
````

El backend carga los bloques por su `id` con `backend/app/prompts.py`, así que **el texto que se ve aquí es exactamente el que usa la app**. Para cambiar un prompt se edita el archivo, se sube la `version` y se anota el cambio en la tabla de abajo, en un pull request propio.

| Archivo | Para qué | Lo usa la app | Salida estructurada |
|---|---|---|---|
| `01_system.md` | Identidad y reglas de HojaViva (chat RAG y agente) | Sí | `RespuestaRAG` |
| `02_especificacion.md` | Pasar del brief a una especificación técnica | No (desarrollo) | JSON de especificación |
| `03_contenido.md` | Diagnóstico por foto y generación de imágenes de marca | Sí (diagnóstico) | `Diagnostico` |
| `04_interfaz.md` | Generar pantallas con sus estados a partir de los tokens | No (desarrollo) | JSON de pantallas |
| `05_codigo.md` | Instrucciones para el agente de código | No (desarrollo) | Plan por PR |
| `06_evaluacion.md` | Juez que revisa cada respuesta del agente | Sí | `Evaluacion` |

## Historial

| Fecha | Archivo | Versión | Cambio |
|---|---|---|---|
| 2026-12-19 | todos | 1.0 | Versión inicial |
