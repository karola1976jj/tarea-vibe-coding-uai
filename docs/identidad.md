# Identidad · HojaViva 🌿

> Versión 1.0 · 19 de diciembre de 2026

## Nombre

**HojaViva.** Corto, en español, fácil de decir y de recordar. Une la planta (hoja) con el objetivo de la app (que siga viva). Funciona igual como nombre de app en la tienda, ícono y dominio.

**Lema:** “Tus plantas, bien cuidadas y con fuente.”

## Personalidad

Cálida, práctica y honesta. Habla de “tú”, en español latinoamericano neutro. Explica con pasos cortos, dice de dónde saca cada consejo y admite cuando no sabe.

## Paleta

| Token | Color | Uso |
|---|---|---|
| `color.primario` | `#2F7D4F` verde hoja | Botones principales, encabezados, íconos activos |
| `color.acento` | `#8BC34A` verde brote | Estados de éxito, chips de cita, destacados |
| `color.fondo` | `#FAF6EC` crema | Fondo general |
| `color.calido` | `#C8693F` terracota | Alertas de urgencia media, maceta del logo |
| `color.texto` | `#1F2A24` carbón | Texto principal |
| `color.agua` | `#4FA3C7` azul gota | Todo lo relacionado con riegos |
| `color.error` | `#B3261E` rojo | Errores y urgencia alta |

Contraste verificado: `#1F2A24` sobre `#FAF6EC` y blanco sobre `#2F7D4F` superan la norma AA para texto normal.

## Tipografía

- Títulos: **Nunito** (redondeada, amable), pesos 700 y 800.
- Texto: **Inter**, pesos 400 y 600.
- Tamaño base 16 px en web y 16 pt en móvil.

## Logo

[`assets/logo.svg`](../assets/logo.svg): maceta terracota con dos hojas en los dos verdes de la marca y una gota azul que representa el registro de riegos. Fondo crema con esquinas redondeadas, listo para ícono de app y favicon.

## Imágenes generadas con IA

Las 3 imágenes se generan con **Imagen 4 en Vertex AI** (proyecto `apphojaviva`) usando los prompts versionados en [`prompts/03_contenido.md`](../prompts/03_contenido.md) y el script [`assets/generar_imagenes.py`](../assets/generar_imagenes.py).

| Imagen | Archivo | Dónde se usa |
|---|---|---|
| Living con plantas (16:9) | `assets/imagenes/hero.png` | Pantalla de inicio en web, presentación |
| Celular fotografiando una hoja (1:1) | `assets/imagenes/diagnostico.png` | Estado vacío de Diagnóstico |
| Maceta con brote (1:1) | `assets/imagenes/vacio.png` | Estado vacío de Mis plantas y Riegos |

## Modalidad distinta del texto

La app **recibe imágenes**: en la pantalla Diagnóstico la persona sube o toma una foto de su planta y el modelo con visión devuelve un diagnóstico estructurado (planta probable, síntomas, problemas, acciones, urgencia y citas a las guías). Endpoint: `POST /api/diagnostico`.
