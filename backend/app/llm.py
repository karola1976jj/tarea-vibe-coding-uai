"""Cliente del modelo (Claude) con fallbacks, control de esfuerzo y registro de uso.

Todo el acceso a la API pasa por aquí, así los tests pueden reemplazarlo por un falso.
Cada llamada escribe una línea JSON en los logs (tokens, latencia, costo estimado) que
Cloud Logging usa para el tablero de operación.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Iterator
from typing import TypeVar

from pydantic import BaseModel

from .config import MODELOS_CON_FALLBACK, PRECIOS, Config

log = logging.getLogger("hojaviva.uso")

T = TypeVar("T", bound=BaseModel)

BETA_FALLBACK = "server-side-fallback-2026-07-01"


class RechazoModelo(Exception):
    """El modelo (y sus fallbacks) rechazó la solicitud por política."""


def costo_usd(modelo: str, entrada: int, salida: int) -> float:
    precio_in, precio_out = PRECIOS.get(modelo, (0.0, 0.0))
    return round((entrada * precio_in + salida * precio_out) / 1_000_000, 6)


def registrar_uso(operacion: str, modelo: str, uso, inicio: float, extra: dict | None = None) -> None:
    entrada = getattr(uso, "input_tokens", 0) or 0
    entrada += getattr(uso, "cache_read_input_tokens", 0) or 0
    entrada += getattr(uso, "cache_creation_input_tokens", 0) or 0
    salida = getattr(uso, "output_tokens", 0) or 0
    registro = {
        "evento": "llm_uso",
        "operacion": operacion,
        "modelo": modelo,
        "tokens_entrada": entrada,
        "tokens_salida": salida,
        "latencia_ms": int((time.perf_counter() - inicio) * 1000),
        "costo_usd": costo_usd(modelo, entrada, salida),
        **(extra or {}),
    }
    log.info(json.dumps(registro, ensure_ascii=False))


class LLM:
    def __init__(self, config: Config, cliente=None):
        self.config = config
        if cliente is None:
            import anthropic

            cliente = anthropic.Anthropic()  # lee ANTHROPIC_API_KEY del entorno
        self.cliente = cliente

    def _extra(self, modelo: str) -> dict:
        if self.config.usar_fallbacks and modelo in MODELOS_CON_FALLBACK:
            return {"betas": [BETA_FALLBACK], "fallbacks": "default"}
        return {}

    @staticmethod
    def _revisar(respuesta) -> None:
        if respuesta.stop_reason == "refusal":
            raise RechazoModelo("El modelo no pudo responder esta solicitud.")

    def estructurado(
        self,
        *,
        operacion: str,
        system: str,
        contenido: list[dict],
        esquema: type[T],
        modelo: str | None = None,
        max_tokens: int = 1500,
        effort: str = "low",
    ) -> T:
        modelo = modelo or self.config.modelo_principal
        inicio = time.perf_counter()
        respuesta = self.cliente.beta.messages.parse(
            model=modelo,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": contenido}],
            output_format=esquema,
            output_config={"effort": effort},
            **self._extra(modelo),
        )
        registrar_uso(operacion, respuesta.model or modelo, respuesta.usage, inicio)
        self._revisar(respuesta)
        if respuesta.parsed_output is None:
            raise ValueError(f"Salida estructurada vacía (stop_reason={respuesta.stop_reason})")
        return respuesta.parsed_output

    def con_herramientas(
        self,
        *,
        operacion: str,
        system: str,
        mensajes: list[dict],
        herramientas: list[dict],
        max_tokens: int = 1500,
        effort: str = "low",
    ):
        modelo = self.config.modelo_principal
        inicio = time.perf_counter()
        respuesta = self.cliente.beta.messages.create(
            model=modelo,
            max_tokens=max_tokens,
            system=system,
            messages=mensajes,
            tools=herramientas,
            tool_choice={"type": "auto"},
            output_config={"effort": effort},
            **self._extra(modelo),
        )
        registrar_uso(operacion, respuesta.model or modelo, respuesta.usage, inicio)
        self._revisar(respuesta)
        return respuesta

    def stream_texto(
        self,
        *,
        operacion: str,
        system: str,
        contenido: list[dict],
        max_tokens: int = 1200,
        effort: str = "low",
    ) -> Iterator[str]:
        modelo = self.config.modelo_principal
        inicio = time.perf_counter()
        with self.cliente.beta.messages.stream(
            model=modelo,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": contenido}],
            output_config={"effort": effort},
            **self._extra(modelo),
        ) as stream:
            primer = None
            for texto in stream.text_stream:
                if primer is None:
                    primer = int((time.perf_counter() - inicio) * 1000)
                yield texto
            final = stream.get_final_message()
        registrar_uso(operacion, final.model or modelo, final.usage, inicio, {"primer_token_ms": primer})
        self._revisar(final)
