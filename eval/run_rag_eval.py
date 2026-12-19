"""Evalúa el RAG con eval/preguntas_rag.csv.

Uso (desde la raíz del repositorio):
    python eval/run_rag_eval.py --solo-recuperacion   # sin API: ¿la guía esperada está en el top-5?
    python eval/run_rag_eval.py                       # con ANTHROPIC_API_KEY: respuesta completa

Una pregunta es correcta si (1) la respuesta cita la guía esperada y (2) contiene todas las
palabras clave (separadas por |, sin importar tildes ni mayúsculas).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from app.chat import responder  # noqa: E402
from app.config import obtener_config  # noqa: E402
from app.llm import LLM  # noqa: E402
from app.rag import IndiceRAG  # noqa: E402


def sin_tildes(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo-recuperacion", action="store_true")
    ap.add_argument("--k", type=int, default=5)
    args = ap.parse_args()

    config = obtener_config()
    rag = IndiceRAG(embeddings=config.embeddings, modelo_embeddings=config.modelo_embeddings)
    llm = None if args.solo_recuperacion else LLM(config)
    filas = list(csv.DictReader((RAIZ / "eval" / "preguntas_rag.csv").read_text(encoding="utf-8").splitlines()))
    resultados, correctas = [], 0

    for f in filas:
        frags = rag.buscar(f["pregunta"], k=args.k)
        recuperada = f["guia_esperada"] in {x.guia_id for x in frags}
        r = {
            "id": f["id"],
            "pregunta": f["pregunta"],
            "recuperados": [x.id for x in frags],
            "guia_recuperada": recuperada,
        }
        if args.solo_recuperacion:
            ok = recuperada
        else:
            resp = responder(llm, rag, f["pregunta"], k=args.k)
            cita_ok = f["guia_esperada"] in {c.guia_id for c in resp.citas}
            texto = sin_tildes(resp.respuesta)
            faltan = [p for p in f["palabras_clave"].split("|") if sin_tildes(p) not in texto]
            ok = cita_ok and not faltan
            r.update(
                {"respuesta": resp.respuesta, "citas": [c.id for c in resp.citas], "cita_ok": cita_ok, "faltan": faltan}
            )
        r["correcta"] = ok
        correctas += ok
        resultados.append(r)
        print(f"[{'OK ' if ok else 'MAL'}] {f['id']:>2}. {f['pregunta'][:70]}")

    modo = "recuperacion" if args.solo_recuperacion else "completo"
    print(f"\nResultado ({modo}, embeddings={rag.usa_embeddings}): {correctas}/{len(filas)}")
    salida = RAIZ / "eval" / "resultados"
    salida.mkdir(exist_ok=True)
    nombre = salida / f"rag_{modo}_{datetime.now():%Y%m%d_%H%M}.json"
    nombre.write_text(
        json.dumps(
            {"correctas": correctas, "total": len(filas), "embeddings": rag.usa_embeddings, "detalle": resultados},
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"Detalle en {nombre.relative_to(RAIZ)}")
    return 0 if correctas >= 8 else 1


if __name__ == "__main__":
    raise SystemExit(main())
