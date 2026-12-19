"""RAG de HojaViva: chunking por sección, búsqueda híbrida (BM25 + embeddings) y citas.

- Chunking: cada guía de rag/guias se divide por sus títulos "## ". Cada sección es un
  fragmento con id "G03#2" (guía 03, sección 2). Las secciones largas se parten en
  trozos de ~900 caracteres con solapamiento de una oración.
- Embeddings: modelo multilingüe local con fastembed (ONNX, sin costo por consulta).
  Si no está disponible, la búsqueda sigue funcionando solo con BM25.
- Fusión: Reciprocal Rank Fusion (RRF) entre el ranking BM25 y el de embeddings.
"""

from __future__ import annotations

import logging
import math
import os
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .config import RAIZ

log = logging.getLogger(__name__)

MAX_CARACTERES = 900

_STOPWORDS = set(
    """a al algo algun alguna algunas alguno algunos ante antes como con contra cual cuales
    cuando de del desde donde dos e el ella ellas ellos en entre era es esa esas ese eso esos
    esta estan estas este esto estos fue ha hace hacer hasta hay la las le les lo los mas me
    mi mis mucho muy nada ni no nos o otra otro para pero poco por porque que quien se sea
    ser si sin sobre son su sus tambien te tengo tiene tu tus un una uno unos y ya yo
    cada debo puedo mia mio""".split()
)


def normalizar(texto: str) -> list[str]:
    """Minúsculas, sin tildes, sin stopwords y con un stemming muy simple."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    tokens = re.findall(r"[a-z0-9]+", texto)
    salida = []
    for t in tokens:
        if t in _STOPWORDS or len(t) < 2:
            continue
        for sufijo in ("mente", "ciones", "cion", "es", "s"):
            if len(t) > len(sufijo) + 3 and t.endswith(sufijo):
                t = t[: -len(sufijo)]
                break
        salida.append(t)
    return salida


@dataclass
class Fragmento:
    id: str
    guia_id: str
    titulo: str
    seccion: str
    texto: str
    archivo: str
    puntaje: float = 0.0

    def para_prompt(self) -> str:
        return f'<fragmento id="{self.id}" guia="{self.titulo}" seccion="{self.seccion}">\n{self.texto}\n</fragmento>'

    def cita(self) -> dict:
        return {
            "id": self.id,
            "guia_id": self.guia_id,
            "titulo": self.titulo,
            "seccion": self.seccion,
            "archivo": self.archivo,
        }


@dataclass
class Guia:
    id: str
    titulo: str
    archivo: str
    secciones: list[tuple[str, str]] = field(default_factory=list)


def leer_guia(ruta: Path) -> Guia:
    texto = ruta.read_text(encoding="utf-8")
    meta = {}
    if texto.startswith("---"):
        _, cabecera, texto = texto.split("---", 2)
        for linea in cabecera.strip().splitlines():
            clave, _, valor = linea.partition(":")
            meta[clave.strip()] = valor.strip()
    guia = Guia(id=meta["id"], titulo=meta["titulo"], archivo=ruta.name)
    actual, cuerpo = None, []
    for linea in texto.splitlines():
        if linea.startswith("## "):
            if actual:
                guia.secciones.append((actual, "\n".join(cuerpo).strip()))
            actual, cuerpo = linea[3:].strip(), []
        elif actual:
            cuerpo.append(linea)
    if actual:
        guia.secciones.append((actual, "\n".join(cuerpo).strip()))
    return guia


def _partir(texto: str) -> list[str]:
    if len(texto) <= MAX_CARACTERES:
        return [texto]
    oraciones = re.split(r"(?<=[.!?])\s+", texto)
    trozos, actual = [], []
    for oracion in oraciones:
        if actual and len(" ".join(actual + [oracion])) > MAX_CARACTERES:
            trozos.append(" ".join(actual))
            actual = [actual[-1]]  # solapamiento de una oración
        actual.append(oracion)
    if actual:
        trozos.append(" ".join(actual))
    return trozos


def fragmentar(guias: list[Guia]) -> list[Fragmento]:
    fragmentos = []
    for guia in guias:
        n = 0
        for seccion, cuerpo in guia.secciones:
            for trozo in _partir(cuerpo):
                n += 1
                fragmentos.append(
                    Fragmento(
                        id=f"{guia.id}#{n}",
                        guia_id=guia.id,
                        titulo=guia.titulo,
                        seccion=seccion,
                        texto=trozo,
                        archivo=guia.archivo,
                    )
                )
    return fragmentos


class BM25:
    def __init__(self, documentos: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(d) for d in documentos]
        self.largos = [len(d) for d in documentos]
        self.promedio = sum(self.largos) / max(len(self.largos), 1)
        df = Counter(t for d in documentos for t in set(d))
        n = len(documentos)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def puntajes(self, consulta: list[str]) -> list[float]:
        salida = []
        for doc, largo in zip(self.docs, self.largos, strict=True):
            s = 0.0
            for t in consulta:
                if t not in doc:
                    continue
                tf = doc[t]
                s += self.idf[t] * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * largo / self.promedio))
            salida.append(s)
        return salida


class Embeddings:
    """Embeddings densos con fastembed. Opcional: si falla la carga, se desactiva."""

    def __init__(self, modelo: str):
        from fastembed import TextEmbedding  # import diferido: es pesado

        self.modelo = TextEmbedding(modelo, cache_dir=os.getenv("FASTEMBED_CACHE"))

    def vectores(self, textos: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self.modelo.embed(textos)]


def _coseno(a: list[float], b: list[float]) -> float:
    num = sum(x * y for x, y in zip(a, b, strict=True))
    den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return num / den if den else 0.0


class IndiceRAG:
    def __init__(self, carpeta: Path | None = None, embeddings: str = "ninguno", modelo_embeddings: str = ""):
        carpeta = carpeta or RAIZ / "rag" / "guias"
        self.guias = [leer_guia(p) for p in sorted(carpeta.glob("*.md"))]
        self.fragmentos = fragmentar(self.guias)
        self.por_id = {f.id: f for f in self.fragmentos}
        textos = [f"{f.titulo}. {f.seccion}. {f.texto}" for f in self.fragmentos]
        self.bm25 = BM25([normalizar(t) for t in textos])
        self.emb: Embeddings | None = None
        self.vectores: list[list[float]] = []
        if embeddings == "fastembed":
            try:
                self.emb = Embeddings(modelo_embeddings)
                self.vectores = self.emb.vectores(textos)
            except Exception as exc:  # noqa: BLE001 - seguimos con BM25
                log.warning("Embeddings desactivados, se usa solo BM25: %s", exc)
                self.emb = None
        log.info(
            "RAG listo: %d guías, %d fragmentos, embeddings=%s", len(self.guias), len(self.fragmentos), bool(self.emb)
        )

    @property
    def usa_embeddings(self) -> bool:
        return self.emb is not None

    def buscar(self, consulta: str, k: int = 5) -> list[Fragmento]:
        rankings = []
        bm = self.bm25.puntajes(normalizar(consulta))
        rankings.append(sorted(range(len(bm)), key=lambda i: -bm[i]))
        if self.emb:
            q = self.emb.vectores([consulta])[0]
            dens = [_coseno(q, v) for v in self.vectores]
            rankings.append(sorted(range(len(dens)), key=lambda i: -dens[i]))
        # Reciprocal Rank Fusion
        rrf: dict[int, float] = {}
        for ranking in rankings:
            for pos, i in enumerate(ranking):
                rrf[i] = rrf.get(i, 0.0) + 1.0 / (60 + pos + 1)
        mejores = sorted(rrf, key=lambda i: -rrf[i])[:k]
        resultado = []
        for i in mejores:
            f = self.fragmentos[i]
            resultado.append(Fragmento(**{**f.__dict__, "puntaje": round(rrf[i], 5)}))
        return resultado

    def listar_guias(self) -> list[dict]:
        return [
            {"id": g.id, "titulo": g.titulo, "archivo": g.archivo, "secciones": [s for s, _ in g.secciones]}
            for g in self.guias
        ]


def bloque_guias(fragmentos: list[Fragmento]) -> str:
    return "<guias>\n" + "\n".join(f.para_prompt() for f in fragmentos) + "\n</guias>"
