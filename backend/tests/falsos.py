"""Cliente falso de Anthropic para tests: devuelve respuestas guionadas sin llamar a la API."""

from __future__ import annotations

import copy

from anthropic.types.beta import BetaMessage


def mensaje(contenido: list[dict], stop_reason: str = "end_turn") -> BetaMessage:
    return BetaMessage.model_validate(
        {
            "id": "msg_falso",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-5",
            "content": contenido,
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 100, "output_tokens": 20},
        }
    )


def texto(t: str) -> BetaMessage:
    return mensaje([{"type": "text", "text": t}])


def herramienta(nombre: str, entrada: dict, id_: str = "toolu_1", previo: str = "") -> BetaMessage:
    bloques = [{"type": "text", "text": previo}] if previo else []
    bloques.append({"type": "tool_use", "id": id_, "name": nombre, "input": entrada})
    return mensaje(bloques, stop_reason="tool_use")


class _Parsed:
    def __init__(self, salida, stop_reason="end_turn"):
        self.parsed_output = salida
        self.stop_reason = stop_reason
        self.model = "claude-opus-5-5"
        self.usage = type("U", (), {"input_tokens": 50, "output_tokens": 10})()


class _Stream:
    def __init__(self, trozos):
        self.text_stream = iter(trozos)
        self._final = texto("".join(trozos))

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self._final


class _Mensajes:
    def __init__(self, padre):
        self.padre = padre

    def create(self, **kw):
        self.padre.llamadas.append(("create", copy.deepcopy(kw)))
        return self.padre.guion_create.pop(0)

    def parse(self, **kw):
        self.padre.llamadas.append(("parse", kw))
        fabrica = self.padre.parse_por_esquema[kw["output_format"].__name__]
        return _Parsed(fabrica(kw))

    def stream(self, **kw):
        self.padre.llamadas.append(("stream", kw))
        return _Stream(self.padre.trozos_stream)


class ClienteFalso:
    def __init__(self):
        self.llamadas: list = []
        self.guion_create: list = []
        self.parse_por_esquema: dict = {}
        self.trozos_stream: list[str] = []
        self.beta = type("B", (), {})()
        self.beta.messages = _Mensajes(self)
