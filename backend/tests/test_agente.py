from tests.falsos import herramienta, texto

SESION = "sesion-de-prueba-1"


def test_escritura_requiere_confirmacion_y_se_guarda_al_aprobar(cliente, falso):
    falso.guion_create = [
        herramienta("registrar_riego", {"planta": "potus", "fecha": "2026-12-19", "cantidad_ml": 300, "nota": None}),
        texto("Listo, guardé el riego del potus."),
    ]
    r = cliente.post("/api/agente", json={"session_id": SESION, "mensaje": "Regué el potus con 300 ml"})
    datos = r.json()
    assert datos["tipo"] == "confirmacion"
    assert cliente.get("/api/riegos", params={"session_id": SESION}).json() == []  # nada guardado aún

    r = cliente.post(
        "/api/agente/confirmar",
        json={"session_id": SESION, "accion_id": datos["accion_pendiente"]["accion_id"], "aprobar": True},
    )
    datos = r.json()
    assert datos["tipo"] == "respuesta" and datos["acciones"][0]["estado"] == "guardado"
    assert datos["evaluacion"]["aprobado"] is True
    riegos = cliente.get("/api/riegos", params={"session_id": SESION}).json()
    assert len(riegos) == 1 and riegos[0]["planta"] == "potus"
    # El modelo recibió el resultado "guardado"
    _, kw = falso.llamadas[-2]
    ultimo = kw["messages"][-1]["content"][-1]
    assert ultimo["type"] == "tool_result" and "guardado" in ultimo["content"]


def test_rechazo_no_guarda(cliente, falso):
    falso.guion_create = [
        herramienta(
            "registrar_riego", {"planta": "monstera", "fecha": "2026-12-19", "cantidad_ml": None, "nota": None}
        ),
        texto("Ok, no lo guardo."),
    ]
    datos = cliente.post("/api/agente", json={"session_id": SESION, "mensaje": "Regué la monstera"}).json()
    r = cliente.post(
        "/api/agente/confirmar",
        json={"session_id": SESION, "accion_id": datos["accion_pendiente"]["accion_id"], "aprobar": False},
    )
    assert r.json()["acciones"][0]["estado"] == "rechazado"
    assert cliente.get("/api/riegos", params={"session_id": SESION}).json() == []


def test_mensaje_nuevo_sin_confirmar_cuenta_como_rechazo(cliente, falso):
    falso.guion_create = [
        herramienta("registrar_riego", {"planta": "ficus", "fecha": "2026-12-19", "cantidad_ml": None, "nota": None}),
        texto("Entendido, no guardé nada. ¿Qué más necesitas?"),
    ]
    cliente.post("/api/agente", json={"session_id": SESION, "mensaje": "Regué el ficus"})
    datos = cliente.post("/api/agente", json={"session_id": SESION, "mensaje": "mejor no, olvídalo"}).json()
    assert datos["acciones"][0]["estado"] == "rechazado"
    assert cliente.get("/api/riegos", params={"session_id": SESION}).json() == []


def test_herramienta_de_lectura_se_ejecuta_sin_confirmar(cliente, falso):
    falso.guion_create = [
        herramienta("buscar_guias", {"consulta": "riego sansevieria"}),
        texto("Cada 2 a 3 semanas [G09#3]."),
    ]
    datos = cliente.post(
        "/api/agente", json={"session_id": SESION, "mensaje": "¿Cada cuánto riego la sansevieria?"}
    ).json()
    assert datos["tipo"] == "respuesta" and "G09" in datos["texto"]


def test_confirmar_id_incorrecto_da_404(cliente):
    r = cliente.post("/api/agente/confirmar", json={"session_id": SESION, "accion_id": "nope", "aprobar": True})
    assert r.status_code == 404
