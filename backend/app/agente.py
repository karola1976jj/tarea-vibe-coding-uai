"""Agente de riegos con 3 herramientas, confirmación humana y evaluador.

Herramientas:
- buscar_guias      (lectura) busca en las 15 guías.
- consultar_riegos  (lectura) lee el historial de riegos de la sesión.
- registrar_riego   (ESCRITURA) nunca se ejecuta directo: queda pendiente hasta que la
                    persona llama a POST /api/agente/confirmar con aprobar=true.

El bucle es manual (no tool runner) justamente para poder detenerse antes de escribir.
"""

from __future__ import annotations

import json
from datetime import datetime
from zoneinfo import ZoneInfo

from .esquemas import AccionEjecutada, AccionPendiente, Evaluacion, RespuestaAgente, RiegoPropuesto
from .llm import LLM, RechazoModelo
from .memoria import MAX_MENSAJES, Memoria
from .prompts import prompt
from .rag import IndiceRAG

MAX_ITERACIONES = 6

HERRAMIENTAS = [
    {
        "name": "buscar_guias",
        "description": "Busca en las 15 guías de cuidado de HojaViva y devuelve los fragmentos más relevantes con su id para citar.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"consulta": {"type": "string", "description": "Qué buscar, en español"}},
            "required": ["consulta"],
            "additionalProperties": False,
        },
    },
    {
        "name": "consultar_riegos",
        "description": "Lee los riegos ya guardados de la persona. Opcionalmente filtra por planta. Solo lectura.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "planta": {"type": ["string", "null"], "description": "Nombre de la planta o null para todas"}
            },
            "required": ["planta"],
            "additionalProperties": False,
        },
    },
    {
        "name": "registrar_riego",
        "description": (
            "Guarda un riego en el historial. ACCIÓN DE ESCRITURA: la app pide confirmación a la persona "
            "antes de guardar y devuelve estado 'guardado' o 'rechazado'."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "planta": {"type": "string", "description": "Nombre de la planta, por ejemplo 'potus del living'"},
                "fecha": {"type": "string", "description": "Fecha del riego en formato AAAA-MM-DD"},
                "cantidad_ml": {"type": ["integer", "null"], "description": "Mililitros de agua, o null si no se sabe"},
                "nota": {"type": ["string", "null"], "description": "Nota breve opcional"},
            },
            "required": ["planta", "fecha", "cantidad_ml", "nota"],
            "additionalProperties": False,
        },
    },
]

HERRAMIENTAS_ESCRITURA = {"registrar_riego"}


def _texto(respuesta) -> str:
    return "\n".join(b.text for b in respuesta.content if b.type == "text").strip()


def _resultado(tool_use_id: str, datos, error: bool = False) -> dict:
    bloque = {"type": "tool_result", "tool_use_id": tool_use_id, "content": json.dumps(datos, ensure_ascii=False)}
    if error:
        bloque["is_error"] = True
    return bloque


class Agente:
    def __init__(
        self, llm: LLM, rag: IndiceRAG, memoria: Memoria, zona_horaria: str = "America/Santiago", evaluar: bool = True
    ):
        self.llm = llm
        self.rag = rag
        self.memoria = memoria
        self.zona = ZoneInfo(zona_horaria)
        self.evaluar = evaluar

    # ---------- API pública ----------

    def turno(self, sesion: str, mensaje: str) -> RespuestaAgente:
        historial = self.memoria.historial(sesion)
        pendiente = self.memoria.pendiente(sesion)
        hoy = datetime.now(self.zona).date().isoformat()
        texto = {"type": "text", "text": f"<contexto>Hoy es {hoy}.</contexto>\n{mensaje}"}
        acciones: list[AccionEjecutada] = []

        if pendiente:
            # La persona escribió sin confirmar: la escritura se considera rechazada.
            bloques = pendiente["resultados_previos"] + [
                _resultado(tu["id"], {"estado": "rechazado", "motivo": "La persona envió otro mensaje sin confirmar."})
                for tu in pendiente["tool_uses"]
            ]
            historial.append({"role": "user", "content": bloques + [texto]})
            self.memoria.borrar_pendiente(sesion)
            acciones += [
                AccionEjecutada(herramienta=tu["name"], entrada=tu["input"], estado="rechazado")
                for tu in pendiente["tool_uses"]
            ]
        else:
            if len(historial) > MAX_MENSAJES:
                historial = []
            historial.append({"role": "user", "content": [texto]})
        return self._bucle(sesion, historial, mensaje, acciones)

    def confirmar(self, sesion: str, accion_id: str, aprobar: bool) -> RespuestaAgente:
        pendiente = self.memoria.pendiente(sesion)
        if not pendiente or pendiente["accion_id"] != accion_id:
            raise LookupError("No hay una acción pendiente con ese id (puede haber expirado).")
        historial = self.memoria.historial(sesion)
        acciones: list[AccionEjecutada] = []
        bloques = list(pendiente["resultados_previos"])
        for tu in pendiente["tool_uses"]:
            if aprobar:
                registro = self.memoria.agregar_riego(sesion, tu["input"])
                bloques.append(_resultado(tu["id"], {"estado": "guardado", "riego": registro}))
                acciones.append(AccionEjecutada(herramienta=tu["name"], entrada=tu["input"], estado="guardado"))
            else:
                bloques.append(_resultado(tu["id"], {"estado": "rechazado", "motivo": "La persona no confirmó."}))
                acciones.append(AccionEjecutada(herramienta=tu["name"], entrada=tu["input"], estado="rechazado"))
        historial.append({"role": "user", "content": bloques})
        self.memoria.borrar_pendiente(sesion)
        mensaje = pendiente.get("mensaje_original", "")
        return self._bucle(sesion, historial, mensaje, acciones)

    # ---------- interno ----------

    def _ejecutar_lectura(self, sesion: str, nombre: str, entrada: dict) -> dict:
        if nombre == "buscar_guias":
            frags = self.rag.buscar(entrada["consulta"], k=4)
            return {
                "fragmentos": [{"id": f.id, "guia": f.titulo, "seccion": f.seccion, "texto": f.texto} for f in frags]
            }
        if nombre == "consultar_riegos":
            riegos = self.memoria.riegos(sesion, entrada.get("planta"))
            return {"total": len(riegos), "riegos": riegos[-20:]}
        raise ValueError(f"Herramienta desconocida: {nombre}")

    def _bucle(
        self, sesion: str, historial: list[dict], mensaje: str, acciones: list[AccionEjecutada]
    ) -> RespuestaAgente:
        for _ in range(MAX_ITERACIONES):
            try:
                respuesta = self.llm.con_herramientas(
                    operacion="agente",
                    system=prompt("system_agente"),
                    mensajes=historial,
                    herramientas=HERRAMIENTAS,
                    max_tokens=1500,
                    effort="low",
                )
            except RechazoModelo as exc:
                self.memoria.guardar_historial(sesion, [])  # se empieza una conversación nueva
                return RespuestaAgente(tipo="respuesta", texto=str(exc), acciones=acciones)

            # Se guarda el contenido tal como llegó (incluidos bloques de razonamiento).
            historial.append({"role": "assistant", "content": [b.to_dict() for b in respuesta.content]})
            usos = [b for b in respuesta.content if b.type == "tool_use"]

            if not usos:
                texto = _texto(respuesta) or "Listo."
                self.memoria.guardar_historial(sesion, historial)
                return RespuestaAgente(
                    tipo="respuesta", texto=texto, acciones=acciones, evaluacion=self._evaluar(mensaje, texto, acciones)
                )

            resultados, escrituras = [], []
            for uso in usos:
                if uso.name in HERRAMIENTAS_ESCRITURA:
                    escrituras.append({"id": uso.id, "name": uso.name, "input": dict(uso.input)})
                    continue
                try:
                    resultados.append(_resultado(uso.id, self._ejecutar_lectura(sesion, uso.name, dict(uso.input))))
                except Exception as exc:  # noqa: BLE001 - se informa al modelo
                    resultados.append(_resultado(uso.id, {"error": str(exc)}, error=True))

            if escrituras:
                riegos = [RiegoPropuesto(**e["input"]) for e in escrituras]
                resumen = ", ".join(f"{r.planta} ({r.fecha})" for r in riegos)
                accion_id = self.memoria.guardar_pendiente(
                    sesion, {"tool_uses": escrituras, "resultados_previos": resultados, "mensaje_original": mensaje}
                )
                self.memoria.guardar_historial(sesion, historial)
                return RespuestaAgente(
                    tipo="confirmacion",
                    texto=_texto(respuesta) or f"¿Quieres que guarde este riego: {resumen}?",
                    accion_pendiente=AccionPendiente(
                        accion_id=accion_id, riegos=riegos, mensaje_confirmacion=f"¿Guardo el riego de {resumen}?"
                    ),
                    acciones=acciones,
                )

            historial.append({"role": "user", "content": resultados})

        self.memoria.guardar_historial(sesion, [])
        return RespuestaAgente(
            tipo="respuesta", texto="Me enredé con esta solicitud. ¿Puedes decirla de otra forma?", acciones=acciones
        )

    def _evaluar(self, mensaje: str, texto: str, acciones: list[AccionEjecutada]) -> Evaluacion | None:
        if not self.evaluar:
            return None
        try:
            return self.llm.estructurado(
                operacion="evaluador",
                system=prompt("evaluador"),
                contenido=[
                    {
                        "type": "text",
                        "text": (
                            f"<mensaje>{mensaje}</mensaje>\n<respuesta>{texto}</respuesta>\n"
                            f"<acciones>{json.dumps([a.model_dump() for a in acciones], ensure_ascii=False)}</acciones>"
                        ),
                    }
                ],
                esquema=Evaluacion,
                modelo=self.llm.config.modelo_evaluador,
                max_tokens=400,
                effort="low",
            )
        except Exception:  # noqa: BLE001 - el evaluador nunca bloquea la respuesta
            return None
