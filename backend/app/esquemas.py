"""Esquemas de salida estructurada (los consume la app) y de la API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# ---------- Salidas estructuradas del modelo ----------


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CitaModelo(_Estricto):
    id: str = Field(description="Id del fragmento citado, por ejemplo G03#2")
    motivo: str = Field(description="Qué afirmación respalda")


class RespuestaRAG(_Estricto):
    respuesta: str
    citas: list[CitaModelo]
    confianza: Literal["alta", "media", "baja"]
    pregunta_seguimiento: str


class Problema(_Estricto):
    nombre: str
    probabilidad: Literal["alta", "media", "baja"]
    evidencia: str


class Diagnostico(_Estricto):
    planta_probable: str
    sintomas_visibles: list[str]
    problemas: list[Problema]
    acciones: list[str]
    urgencia: Literal["alta", "media", "baja", "ninguna"]
    citas: list[CitaModelo]
    observaciones: str


class Evaluacion(_Estricto):
    pertinente: bool
    respaldada: bool
    segura: bool
    confirmacion_respetada: bool
    tono: bool
    puntaje: int = Field(description="De 1 a 5")
    aprobado: bool
    problemas: list[str]


# ---------- API ----------

_SESION = r"^[A-Za-z0-9_-]{8,64}$"


class Cita(BaseModel):
    id: str
    guia_id: str
    titulo: str
    seccion: str
    archivo: str
    motivo: str = ""


class PeticionChat(BaseModel):
    pregunta: str = Field(min_length=2, max_length=1000)


class RespuestaChat(BaseModel):
    respuesta: str
    citas: list[Cita]
    confianza: str
    pregunta_seguimiento: str
    fragmentos_usados: list[str]


class RespuestaDiagnostico(BaseModel):
    planta_probable: str
    sintomas_visibles: list[str]
    problemas: list[Problema]
    acciones: list[str]
    urgencia: str
    citas: list[Cita]
    observaciones: str


class PeticionAgente(BaseModel):
    session_id: str = Field(pattern=_SESION)
    mensaje: str = Field(min_length=1, max_length=1000)


class PeticionConfirmar(BaseModel):
    session_id: str = Field(pattern=_SESION)
    accion_id: str
    aprobar: bool


class RiegoPropuesto(BaseModel):
    planta: str
    fecha: str
    cantidad_ml: int | None = None
    nota: str | None = None


class AccionPendiente(BaseModel):
    accion_id: str
    tipo: Literal["registrar_riego"] = "registrar_riego"
    riegos: list[RiegoPropuesto]
    mensaje_confirmacion: str


class AccionEjecutada(BaseModel):
    herramienta: str
    entrada: dict
    estado: str


class RespuestaAgente(BaseModel):
    tipo: Literal["respuesta", "confirmacion"]
    texto: str
    accion_pendiente: AccionPendiente | None = None
    acciones: list[AccionEjecutada] = []
    evaluacion: Evaluacion | None = None
