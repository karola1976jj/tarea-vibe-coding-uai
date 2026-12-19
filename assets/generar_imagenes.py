"""Genera las 3 imágenes de identidad de HojaViva con Imagen 4 en Vertex AI.

Los prompts vienen de prompts/03_contenido.md (ids imagen_hero, imagen_diagnostico, imagen_vacio).

Uso en Cloud Shell (ya autenticado con tu cuenta de Google Cloud):
    pip install google-genai
    gcloud services enable aiplatform.googleapis.com --project apphojaviva
    python assets/generar_imagenes.py --proyecto apphojaviva
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
IMAGENES = {"imagen_hero": "16:9", "imagen_diagnostico": "1:1", "imagen_vacio": "1:1"}


def leer_prompts() -> dict[str, str]:
    texto = (RAIZ / "prompts" / "03_contenido.md").read_text(encoding="utf-8")
    return {n: t.strip() for n, t in re.findall(r"```prompt id=(\w+)\n(.*?)\n```", texto, re.DOTALL)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--proyecto", required=True)
    ap.add_argument("--region", default="us-central1")
    ap.add_argument("--modelo", default="imagen-4.0-generate-001")
    args = ap.parse_args()

    from google import genai
    from google.genai import types

    cliente = genai.Client(vertexai=True, project=args.proyecto, location=args.region)
    prompts = leer_prompts()
    destino = RAIZ / "assets" / "imagenes"
    destino.mkdir(exist_ok=True)
    for nombre, formato in IMAGENES.items():
        r = cliente.models.generate_images(
            model=args.modelo,
            prompt=prompts[nombre],
            config=types.GenerateImagesConfig(number_of_images=1, aspect_ratio=formato),
        )
        ruta = destino / f"{nombre.removeprefix('imagen_')}.png"
        r.generated_images[0].image.save(str(ruta))
        print(f"Guardada {ruta.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
