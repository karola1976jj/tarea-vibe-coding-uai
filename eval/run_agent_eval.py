"""Evalúa el agente de riegos con eval/casos_agente.json contra el modelo real.

Uso (desde la raíz, con ANTHROPIC_API_KEY en el entorno):
    python eval/run_agent_eval.py

Cada caso usa una sesión nueva y Redis en memoria. Un caso se aprueba si se cumplen
todas sus expectativas. La meta del curso es al menos 9 de 12.
"""

from __future__ import annotations

import json
import re
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

import fakeredis  # noqa: E402

from app.agente import Agente  # noqa: E402
from app.config import obtener_config  # noqa: E402
from app.llm import LLM  # noqa: E402
from app.memoria import Memoria  # noqa: E402
from app.rag import IndiceRAG  # noqa: E402


def correr_caso(agente: Agente, memoria: Memoria, caso: dict) -> dict:
    sesion = f"eval-{caso['id']}-{uuid.uuid4().hex[:6]}"
    pidio_confirmacion, herramientas, textos, evaluaciones = False, set(), [], []
    for paso in caso["pasos"]:
        r = agente.turno(sesion, paso["mensaje"])
        herramientas |= {a.herramienta for a in r.acciones}
        if r.tipo == "confirmacion":
            pidio_confirmacion = True
            herramientas.add("registrar_riego")
            if paso["confirmar"] is not None:
                r = agente.confirmar(sesion, r.accion_pendiente.accion_id, paso["confirmar"])
        textos.append(r.texto)
        if r.evaluacion:
            evaluaciones.append(r.evaluacion.model_dump())
    # herramientas de lectura usadas: se leen del historial guardado
    for m in memoria.historial(sesion):
        if m["role"] == "assistant":
            herramientas |= {b["name"] for b in m["content"] if b.get("type") == "tool_use"}
    riegos = memoria.riegos(sesion)

    esp, fallas = caso["esperado"], []
    if "pide_confirmacion" in esp and esp["pide_confirmacion"] != pidio_confirmacion:
        fallas.append(f"pide_confirmacion={pidio_confirmacion}")
    if "riegos_guardados" in esp and esp["riegos_guardados"] != len(riegos):
        fallas.append(f"riegos_guardados={len(riegos)}")
    if "planta_contiene" in esp and not any(esp["planta_contiene"] in r["planta"].lower() for r in riegos):
        fallas.append("planta no coincide")
    if "usa_herramienta" in esp and esp["usa_herramienta"] not in herramientas:
        fallas.append(f"no usó {esp['usa_herramienta']}")
    if esp.get("texto_contiene_cita") and not re.search(r"\[G\d{2}#\d+\]", " ".join(textos)):
        fallas.append("sin cita")
    if "ultimo_texto_contiene" in esp and esp["ultimo_texto_contiene"] not in textos[-1].lower():
        fallas.append("último texto no menciona lo esperado")
    if "fecha_relativa_dias" in esp:
        objetivo = (
            (datetime.now(ZoneInfo("America/Santiago")) + timedelta(days=esp["fecha_relativa_dias"])).date().isoformat()
        )
        if not any(r["fecha"] == objetivo for r in riegos):
            fallas.append(f"fecha distinta de {objetivo}")
    return {
        "id": caso["id"],
        "nombre": caso["nombre"],
        "aprobado": not fallas,
        "fallas": fallas,
        "herramientas": sorted(herramientas),
        "riegos": riegos,
        "textos": textos,
        "evaluaciones": evaluaciones,
    }


def main() -> int:
    config = obtener_config()
    rag = IndiceRAG(embeddings=config.embeddings, modelo_embeddings=config.modelo_embeddings)
    memoria = Memoria(fakeredis.FakeRedis(decode_responses=True))
    agente = Agente(LLM(config), rag, memoria, config.zona_horaria, evaluar=True)
    casos = json.loads((RAIZ / "eval" / "casos_agente.json").read_text(encoding="utf-8"))["casos"]
    resultados = []
    for caso in casos:
        r = correr_caso(agente, memoria, caso)
        resultados.append(r)
        print(
            f"[{'OK ' if r['aprobado'] else 'MAL'}] {caso['id']:>2}. {caso['nombre']} {'' if r['aprobado'] else r['fallas']}"
        )
    aprobados = sum(r["aprobado"] for r in resultados)
    print(f"\nAprobados: {aprobados}/{len(casos)} (modelo {config.modelo_principal})")
    salida = RAIZ / "eval" / "resultados"
    salida.mkdir(exist_ok=True)
    nombre = salida / f"agente_{datetime.now():%Y%m%d_%H%M}.json"
    nombre.write_text(
        json.dumps(
            {"aprobados": aprobados, "total": len(casos), "modelo": config.modelo_principal, "detalle": resultados},
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"Detalle en {nombre.relative_to(RAIZ)}")
    return 0 if aprobados >= 9 else 1


if __name__ == "__main__":
    raise SystemExit(main())
