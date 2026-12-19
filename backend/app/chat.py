"""Preguntas con RAG: respuesta estructurada con citas y versión en streaming (SSE)."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator

from .esquemas import Cita, CitaModelo, RespuestaChat, RespuestaRAG
from .llm import LLM, RechazoModelo
from .prompts import prompt
from .rag import Fragmento, IndiceRAG, bloque_guias

_MARCA_CITA = re.compile(r"\[(G\d{2}#\d+)\]")


def validar_citas(citas: list[CitaModelo], fragmentos: list[Fragmento]) -> list[Cita]:
    """Deja solo citas a fragmentos realmente recuperados (evita ids inventados)."""
    por_id = {f.id: f for f in fragmentos}
    salida, vistos = [], set()
    for c in citas:
        f = por_id.get(c.id)
        if f and c.id not in vistos:
            vistos.add(c.id)
            salida.append(Cita(**f.cita(), motivo=c.motivo))
    return salida


def _contenido(pregunta: str, fragmentos: list[Fragmento]) -> list[dict]:
    return [
        {"type": "text", "text": bloque_guias(fragmentos)},
        {"type": "text", "text": f"<pregunta>{pregunta}</pregunta>"},
    ]


def responder(llm: LLM, rag: IndiceRAG, pregunta: str, k: int = 5) -> RespuestaChat:
    fragmentos = rag.buscar(pregunta, k=k)
    salida = llm.estructurado(
        operacion="chat",
        system=prompt("system_chat"),
        contenido=_contenido(pregunta, fragmentos),
        esquema=RespuestaRAG,
        max_tokens=1200,
        effort="low",
    )
    return RespuestaChat(
        respuesta=salida.respuesta,
        citas=validar_citas(salida.citas, fragmentos),
        confianza=salida.confianza,
        pregunta_seguimiento=salida.pregunta_seguimiento,
        fragmentos_usados=[f.id for f in fragmentos],
    )


def _sse(evento: str, datos) -> str:
    return f"event: {evento}\ndata: {json.dumps(datos, ensure_ascii=False)}\n\n"


def responder_stream(llm: LLM, rag: IndiceRAG, pregunta: str, k: int = 5) -> Iterator[str]:
    """Eventos SSE: `fragmentos`, varios `texto`, y al final `citas` y `fin` (o `error`)."""
    fragmentos = rag.buscar(pregunta, k=k)
    yield _sse("fragmentos", [f.id for f in fragmentos])
    completo = []
    try:
        for trozo in llm.stream_texto(
            operacion="chat_stream",
            system=prompt("system_chat_stream"),
            contenido=_contenido(pregunta, fragmentos),
        ):
            completo.append(trozo)
            yield _sse("texto", trozo)
    except RechazoModelo as exc:
        yield _sse("error", {"mensaje": str(exc)})
        return
    except Exception:  # noqa: BLE001 - el cliente muestra el estado de error
        yield _sse("error", {"mensaje": "No pudimos completar la respuesta. Intenta de nuevo."})
        return
    ids = _MARCA_CITA.findall("".join(completo))
    citas = validar_citas([CitaModelo(id=i, motivo="") for i in ids], fragmentos)
    yield _sse("citas", [c.model_dump() for c in citas])
    yield _sse("fin", {"ok": True})
