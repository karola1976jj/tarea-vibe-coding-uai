# Brief de producto · HojaViva 🌿

> Versión 1.0 · 19 de diciembre de 2026 · Tarea final, Certificado en AI Context & Vibe Engineering (UAI × XeraX)

## 1. Problema

Muchas personas compran plantas de interior y se les mueren en pocos meses. Las causas más comunes son siempre las mismas: riego en exceso o insuficiente, poca luz y plagas que nadie detecta a tiempo. La información existe, pero está dispersa en foros y videos que se contradicen, y casi nunca dice de dónde sale cada consejo. Además, nadie recuerda cuándo regó cada planta por última vez.

## 2. Usuario

**Persona principal: Valentina, 29 años, vive en un departamento en Santiago.** Tiene entre 5 y 12 plantas (potus, monstera, sansevieria, suculentas). Trabaja de forma híbrida, no tiene jardín y aprende por ensayo y error. Usa el celular para todo y la computadora en el trabajo.

- **Necesita:** saber qué le pasa a una planta mirando una foto, recibir consejos confiables con su fuente y llevar un registro simple de riegos.
- **Le frustra:** consejos genéricos, apps que llenan todo de datos sin pedir permiso y tener que escribir mucho.

## 3. Propuesta de valor

HojaViva es un asistente de cuidado de plantas que:

1. **Responde con citas** a 15 guías de cuidado escritas para el proyecto (RAG). Cada respuesta indica de qué guía sale.
2. **Diagnostica por foto**: subes una imagen y te dice qué le pasa a la planta, con urgencia y acciones concretas.
3. **Registra tus riegos con un agente** que solo guarda algo después de que tú lo confirmas.
4. **Funciona en web y celular** con las mismas 4 pantallas y el mismo backend.

## 4. Las 4 pantallas

| # | Pantalla | Qué hace | Estados |
|---|---|---|---|
| 1 | **Inicio / Mis plantas** | Lista de plantas con su último riego y el próximo sugerido. Acceso rápido a las otras pantallas. | Vacío (“Aún no registras plantas”), cargando, error |
| 2 | **Preguntar** | Chat con el asistente. Las respuestas llegan en streaming y muestran sus citas como chips (“Guía 03 · Riego”). | Vacío con preguntas sugeridas, cargando (escribiendo…), error con reintentar |
| 3 | **Diagnóstico** | Subir o tomar una foto, agregar una nota opcional y ver el diagnóstico con urgencia, acciones y citas. | Vacío (subir foto), cargando (analizando…), error (imagen inválida o servicio caído) |
| 4 | **Riegos** | Conversación con el agente para registrar o consultar riegos. Cada escritura aparece como tarjeta “¿Confirmas?” con Sí / No. Historial de riegos. | Vacío, cargando, pendiente de confirmación, error |

## 5. Alcance

**Dentro:** 15 guías propias, RAG con citas, diagnóstico por foto, agente con 3 tools y confirmación humana, memoria de sesión en Redis, web PWA, app Expo, despliegue en Cloud Run.

**Fuera (declarado):** cuentas de usuario con contraseña (se usa un identificador de sesión anónimo), notificaciones push, catálogo de miles de especies, compras.

## 6. Métricas de éxito

- RAG: al menos 8 de 10 preguntas de prueba correctas y con la cita esperada.
- Agente: al menos 9 de 12 casos aprobados; 0 escrituras sin confirmación.
- Latencia p95 de la primera palabra en el chat menor a 3 s.
- Costo por conversación menor a USD 0,15 con el modelo principal (estimación en `docs/modelo.md`, medición real en `docs/operacion.md`).

## 7. Elección de modelo

Ver la justificación completa con datos en [`docs/modelo.md`](modelo.md). Resumen: **Claude Opus 5.5** como modelo principal (chat, agente y visión) y **Claude Haiku 5.5** como evaluador, ambos configurables por variable de entorno.

## 8. Datos y privacidad

Las guías son contenido propio escrito para el proyecto. Los riegos se guardan asociados a un identificador anónimo de sesión. No se piden nombres, correos ni ubicación. Las fotos no se almacenan: se envían al modelo y se descartan.
