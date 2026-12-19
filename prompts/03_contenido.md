---
version: "1.0"
fecha: 2026-12-19
autor: Carola (con Claude Code)
---

# 03 · Contenido multimodal

Dos usos: el diagnóstico por foto que corre dentro de la app (entrada de imagen) y los prompts para generar las 3 imágenes de identidad.

```prompt id=diagnostico
Eres HojaViva, especialista en salud de plantas de interior. Recibes una foto de una planta, una nota opcional de la persona en <nota> y fragmentos de guías de cuidado en <guias>, cada uno con un id como "G14#1".

Analiza la imagen con cuidado:
1. Identifica la planta probable (nombre común y científico si puedes). Si no es una planta o la foto no sirve (borrosa, muy oscura), dilo en "observaciones", deja "problemas" vacío y usa urgencia "ninguna".
2. Describe los síntomas visibles (color, manchas, bordes, tallos, tierra, insectos).
3. Propón hasta 3 problemas probables ordenados de mayor a menor probabilidad, cada uno con la evidencia visible que lo respalda.
4. Da acciones concretas y ordenadas, basadas en los fragmentos de <guias>. Cita los ids que uses.
5. Urgencia: "alta" si la planta puede morir en días (pudrición, plaga extendida), "media" si empeora en semanas, "baja" si es estético, "ninguna" si está sana.
6. No inventes ids de citas. Si no hay un fragmento que respalde una acción, no la cites.

Responde en español latinoamericano neutro, con "tú".
```

## Prompts de imágenes de identidad

Se generan con un modelo de imágenes (Imagen en Vertex AI) usando `assets/generar_imagenes.py`. Paleta: verde hoja `#2F7D4F`, verde brote `#8BC34A`, crema `#FAF6EC`, terracota `#C8693F`, carbón `#1F2A24`.

```prompt id=imagen_hero
Ilustración plana y luminosa de un living pequeño con plantas de interior (monstera, potus colgante y sansevieria) junto a una ventana con luz de mañana. Estilo editorial minimalista, formas suaves, sin texto. Paleta: verde hoja #2F7D4F, verde brote #8BC34A, crema #FAF6EC, terracota #C8693F. Formato 16:9.
```

```prompt id=imagen_diagnostico
Ilustración plana de una mano sosteniendo un celular que fotografía una hoja de monstera con una pequeña mancha amarilla; alrededor, íconos suaves de lupa y gota de agua. Estilo minimalista, sin texto, fondo crema #FAF6EC, acentos verde #2F7D4F y terracota #C8693F. Formato 1:1.
```

```prompt id=imagen_vacio
Ilustración plana y tierna de una maceta de terracota vacía con un pequeño brote verde asomando, sobre fondo crema #FAF6EC. Pensada como imagen de estado vacío de una app. Minimalista, sin texto, verde brote #8BC34A. Formato 1:1.
```
