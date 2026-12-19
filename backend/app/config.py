"""Configuración leída desde variables de entorno.

Los secretos (ANTHROPIC_API_KEY, REDIS_URL) nunca se escriben en el repositorio:
en Cloud Run se inyectan desde Secret Manager por nombre.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

# Raíz del repositorio (contiene prompts/ y rag/). En Docker es /app.
RAIZ = Path(os.getenv("HOJAVIVA_RAIZ", Path(__file__).resolve().parents[2]))

# USD por millón de tokens (entrada, salida). Fuente: docs/modelo.md.
PRECIOS = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

# Modelos que aceptan el parámetro server-side `fallbacks`.
MODELOS_CON_FALLBACK = {"claude-opus-5-5", "claude-sonnet-5-5"}


class Config(BaseModel):
    modelo_principal: str = "claude-opus-5-5"
    modelo_evaluador: str = "claude-haiku-5-5"
    redis_url: str | None = None
    embeddings: str = "fastembed"  # "fastembed" o "ninguno"
    modelo_embeddings: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    usar_fallbacks: bool = True
    evaluar_respuestas: bool = True
    cors_origenes: list[str] = ["*"]
    zona_horaria: str = "America/Santiago"
    max_bytes_imagen: int = 5 * 1024 * 1024


def _bool(nombre: str, defecto: bool) -> bool:
    valor = os.getenv(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in {"1", "true", "si", "sí", "yes"}


@lru_cache
def obtener_config() -> Config:
    origenes = os.getenv("CORS_ORIGENES", "*")
    return Config(
        modelo_principal=os.getenv("MODELO_PRINCIPAL", "claude-opus-5-5"),
        modelo_evaluador=os.getenv("MODELO_EVALUADOR", "claude-haiku-5-5"),
        redis_url=os.getenv("REDIS_URL") or None,
        embeddings=os.getenv("EMBEDDINGS", "fastembed"),
        usar_fallbacks=_bool("USAR_FALLBACKS", True),
        evaluar_respuestas=_bool("EVALUAR_RESPUESTAS", True),
        cors_origenes=[o.strip() for o in origenes.split(",") if o.strip()],
    )
