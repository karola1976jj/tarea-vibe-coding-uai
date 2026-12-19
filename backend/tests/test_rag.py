from app.prompts import cargar_prompts
from app.rag import normalizar


def test_quince_guias_y_fragmentos(rag):
    assert len(rag.guias) == 15
    assert len(rag.fragmentos) >= 60
    assert all("#" in f.id for f in rag.fragmentos)


def test_normalizar_quita_tildes_y_stopwords():
    assert normalizar("¿Cada cuánto riego las Suculentas?") == ["cuanto", "riego", "suculenta"]


def test_busqueda_encuentra_guia_esperada(rag):
    assert rag.buscar("telarañas finas y puntitos en el envés de las hojas", k=3)[0].guia_id == "G13"
    assert any(f.guia_id == "G15" for f in rag.buscar("mi gato mordió el potus, es tóxico?", k=3))
    assert any(f.guia_id == "G08" for f in rag.buscar("hojas de monstera sin agujeros", k=3))


def test_prompts_cargan_los_ids_que_usa_la_app():
    prompts = cargar_prompts()
    for nombre in ["system_chat", "system_chat_stream", "system_agente", "diagnostico", "evaluador"]:
        assert nombre in prompts and len(prompts[nombre]) > 100
