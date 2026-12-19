import fakeredis
import pytest
from fastapi.testclient import TestClient

from app.config import Config
from app.esquemas import Evaluacion
from app.llm import LLM
from app.main import crear_app
from app.rag import IndiceRAG
from tests.falsos import ClienteFalso


@pytest.fixture(scope="session")
def rag():
    return IndiceRAG(embeddings="ninguno")


@pytest.fixture
def falso():
    c = ClienteFalso()
    c.parse_por_esquema["Evaluacion"] = lambda kw: Evaluacion(
        pertinente=True,
        respaldada=True,
        segura=True,
        confirmacion_respetada=True,
        tono=True,
        puntaje=5,
        aprobado=True,
        problemas=[],
    )
    return c


@pytest.fixture
def cliente(falso, rag):
    config = Config(embeddings="ninguno")
    app = crear_app(
        config=config, llm=LLM(config, cliente=falso), redis_cliente=fakeredis.FakeRedis(decode_responses=True), rag=rag
    )
    with TestClient(app) as c:
        yield c
