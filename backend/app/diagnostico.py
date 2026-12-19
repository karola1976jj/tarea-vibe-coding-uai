"""Diagnóstico por foto: imagen + nota opcional + guías recuperadas -> Diagnostico estructurado."""

from __future__ import annotations

import base64

from .chat import validar_citas
from .esquemas import Diagnostico, RespuestaDiagnostico
from .llm import LLM
from .prompts import prompt
from .rag import IndiceRAG, bloque_guias

TIPOS_PERMITIDOS = {"image/jpeg", "image/png", "image/webp", "image/gif"}

# Firmas de archivo para no confiar solo en el content-type que manda el cliente.
_FIRMAS = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"GIF87a": "image/gif",
    b"GIF89a": "image/gif",
}


class ImagenInvalida(ValueError):
    pass


def detectar_tipo(datos: bytes) -> str:
    for firma, tipo in _FIRMAS.items():
        if datos.startswith(firma):
            return tipo
    if datos[:4] == b"RIFF" and datos[8:12] == b"WEBP":
        return "image/webp"
    raise ImagenInvalida("El archivo no es una imagen JPG, PNG, WEBP o GIF.")


def diagnosticar(
    llm: LLM, rag: IndiceRAG, imagen: bytes, nota: str = "", max_bytes: int = 5 * 1024 * 1024
) -> RespuestaDiagnostico:
    if not imagen:
        raise ImagenInvalida("No llegó ninguna imagen.")
    if len(imagen) > max_bytes:
        raise ImagenInvalida(f"La imagen pesa más de {max_bytes // (1024 * 1024)} MB.")
    tipo = detectar_tipo(imagen)

    consulta = f"{nota} síntomas hojas amarillas manchas marrones plagas riego luz"
    fragmentos = rag.buscar(consulta, k=6)
    contenido = [
        {
            "type": "image",
            "source": {"type": "base64", "media_type": tipo, "data": base64.standard_b64encode(imagen).decode()},
        },
        {"type": "text", "text": bloque_guias(fragmentos)},
        {"type": "text", "text": f"<nota>{nota.strip() or 'Sin nota.'}</nota>"},
    ]
    salida = llm.estructurado(
        operacion="diagnostico",
        system=prompt("diagnostico"),
        contenido=contenido,
        esquema=Diagnostico,
        max_tokens=1500,
        effort="medium",
    )
    return RespuestaDiagnostico(
        **salida.model_dump(exclude={"citas"}),
        citas=validar_citas(salida.citas, fragmentos),
    )
