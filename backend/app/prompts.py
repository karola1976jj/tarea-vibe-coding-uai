"""Carga los prompts versionados desde la carpeta prompts/.

Cada bloque tiene la forma:

    ```prompt id=nombre
    texto
    ```
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from .config import RAIZ

_BLOQUE = re.compile(r"```prompt id=(\w+)\n(.*?)\n```", re.DOTALL)


@lru_cache
def cargar_prompts(carpeta: Path | None = None) -> dict[str, str]:
    carpeta = carpeta or RAIZ / "prompts"
    prompts: dict[str, str] = {}
    for archivo in sorted(carpeta.glob("*.md")):
        for nombre, texto in _BLOQUE.findall(archivo.read_text(encoding="utf-8")):
            if nombre in prompts:
                raise ValueError(f"Prompt duplicado: {nombre} en {archivo.name}")
            prompts[nombre] = texto.strip()
    return prompts


def prompt(nombre: str) -> str:
    prompts = cargar_prompts()
    if nombre not in prompts:
        raise KeyError(f"No existe el prompt '{nombre}' en prompts/")
    return prompts[nombre]
