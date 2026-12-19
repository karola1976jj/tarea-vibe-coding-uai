import base64

from app.esquemas import CitaModelo, Diagnostico, RespuestaRAG

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def test_health(cliente):
    r = cliente.get("/api/health")
    assert r.status_code == 200
    datos = r.json()
    assert datos["estado"] == "ok" and datos["guias"] == 15 and datos["redis"] is True


def test_chat_filtra_citas_inventadas(cliente, falso):
    falso.parse_por_esquema["RespuestaRAG"] = lambda kw: RespuestaRAG(
        respuesta="Riega cuando los primeros 2 a 3 cm estén secos.",
        citas=[CitaModelo(id="G02#1", motivo="regla de oro"), CitaModelo(id="G99#9", motivo="inventada")],
        confianza="alta",
        pregunta_seguimiento="",
    )
    r = cliente.post("/api/chat", json={"pregunta": "¿Cada cuánto debo regar mis plantas de interior?"})
    assert r.status_code == 200
    ids = [c["id"] for c in r.json()["citas"]]
    assert "G99#9" not in ids
    assert ids == ["G02#1"] or ids == []  # solo si G02#1 fue recuperado
    # El system prompt viene de prompts/ y se activa fallbacks para el modelo principal
    _, kw = falso.llamadas[0]
    assert "HojaViva" in kw["system"] and kw["fallbacks"] == "default"


def test_chat_stream_entrega_eventos_y_citas(cliente, falso):
    falso.trozos_stream = ["Riega cuando ", "esté seco [G02#1]."]
    r = cliente.post("/api/chat/stream", json={"pregunta": "regla de oro del riego"})
    assert r.status_code == 200
    cuerpo = r.text
    assert "event: fragmentos" in cuerpo and "event: texto" in cuerpo and "event: fin" in cuerpo
    assert '"G02#1"' in cuerpo


def test_diagnostico_con_imagen(cliente, falso):
    falso.parse_por_esquema["Diagnostico"] = lambda kw: Diagnostico(
        planta_probable="Potus",
        sintomas_visibles=["hojas amarillas"],
        problemas=[{"nombre": "Exceso de riego", "probabilidad": "alta", "evidencia": "hojas blandas"}],
        acciones=["Deja secar el sustrato"],
        urgencia="media",
        citas=[CitaModelo(id="G14#1", motivo="hojas amarillas")],
        observaciones="",
    )
    r = cliente.post(
        "/api/diagnostico", files={"imagen": ("hoja.png", PNG_1PX, "image/png")}, data={"nota": "riego cada 3 días"}
    )
    assert r.status_code == 200, r.text
    assert r.json()["urgencia"] == "media"
    _, kw = falso.llamadas[0]
    assert kw["messages"][0]["content"][0]["type"] == "image"


def test_diagnostico_rechaza_archivo_que_no_es_imagen(cliente):
    r = cliente.post("/api/diagnostico", files={"imagen": ("x.png", b"hola", "image/png")})
    assert r.status_code == 400
