"""API de HojaViva (FastAPI)."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from . import __version__
from .agente import Agente
from .chat import responder, responder_stream
from .config import Config, obtener_config
from .diagnostico import ImagenInvalida, diagnosticar
from .esquemas import (
    PeticionAgente,
    PeticionChat,
    PeticionConfirmar,
    RespuestaAgente,
    RespuestaChat,
    RespuestaDiagnostico,
)
from .llm import LLM, RechazoModelo
from .memoria import Memoria, crear_redis
from .prompts import cargar_prompts
from .rag import IndiceRAG

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("hojaviva")


def crear_app(
    config: Config | None = None, llm: LLM | None = None, redis_cliente=None, rag: IndiceRAG | None = None
) -> FastAPI:
    config = config or obtener_config()

    @asynccontextmanager
    async def ciclo(app: FastAPI):
        cargar_prompts()  # falla temprano si falta un prompt
        app.state.config = config
        app.state.rag = rag or IndiceRAG(embeddings=config.embeddings, modelo_embeddings=config.modelo_embeddings)
        app.state.llm = llm or LLM(config)
        app.state.memoria = Memoria(redis_cliente if redis_cliente is not None else crear_redis(config.redis_url))
        app.state.agente = Agente(
            app.state.llm, app.state.rag, app.state.memoria, config.zona_horaria, evaluar=config.evaluar_respuestas
        )
        yield

    app = FastAPI(title="HojaViva API", version=__version__, lifespan=ciclo)
    app.add_middleware(
        CORSMiddleware, allow_origins=config.cors_origenes, allow_methods=["GET", "POST"], allow_headers=["*"]
    )

    @app.exception_handler(RechazoModelo)
    async def _rechazo(_: Request, exc: RechazoModelo):
        return JSONResponse(status_code=422, content={"detalle": str(exc)})

    @app.exception_handler(Exception)
    async def _error(_: Request, exc: Exception):
        log.exception("Error no controlado: %s", exc)
        return JSONResponse(
            status_code=503, content={"detalle": "El servicio no está disponible. Intenta de nuevo en un momento."}
        )

    @app.get("/api/health")
    def health(request: Request):
        st = request.app.state
        return {
            "estado": "ok",
            "version": __version__,
            "modelo_principal": st.config.modelo_principal,
            "modelo_evaluador": st.config.modelo_evaluador,
            "guias": len(st.rag.guias),
            "fragmentos": len(st.rag.fragmentos),
            "embeddings": st.rag.usa_embeddings,
            "redis": st.memoria.ping(),
        }

    @app.get("/api/guias")
    def guias(request: Request):
        return request.app.state.rag.listar_guias()

    @app.post("/api/chat", response_model=RespuestaChat)
    def chat(peticion: PeticionChat, request: Request):
        st = request.app.state
        return responder(st.llm, st.rag, peticion.pregunta)

    @app.post("/api/chat/stream")
    def chat_stream(peticion: PeticionChat, request: Request):
        st = request.app.state
        return StreamingResponse(
            responder_stream(st.llm, st.rag, peticion.pregunta),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/diagnostico", response_model=RespuestaDiagnostico)
    def diagnostico(request: Request, imagen: UploadFile = File(...), nota: str = Form("", max_length=500)):
        st = request.app.state
        datos = imagen.file.read(st.config.max_bytes_imagen + 1)
        try:
            return diagnosticar(st.llm, st.rag, datos, nota, st.config.max_bytes_imagen)
        except ImagenInvalida as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/agente", response_model=RespuestaAgente)
    def agente(peticion: PeticionAgente, request: Request):
        return request.app.state.agente.turno(peticion.session_id, peticion.mensaje)

    @app.post("/api/agente/confirmar", response_model=RespuestaAgente)
    def confirmar(peticion: PeticionConfirmar, request: Request):
        try:
            return request.app.state.agente.confirmar(peticion.session_id, peticion.accion_id, peticion.aprobar)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/riegos")
    def riegos(request: Request, session_id: str = Query(pattern=r"^[A-Za-z0-9_-]{8,64}$"), planta: str | None = None):
        return request.app.state.memoria.riegos(session_id, planta)

    return app


app = crear_app()
