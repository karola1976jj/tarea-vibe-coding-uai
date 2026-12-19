"""Memoria de sesión y registro de riegos en Redis.

- hv:hist:{sesion}  historial de la conversación con el agente (JSON, expira en 24 h)
- hv:pend:{sesion}  acción de escritura pendiente de confirmación (expira en 30 min)
- hv:riegos:{sesion} lista de riegos confirmados (expira en 180 días)

Si no hay REDIS_URL (desarrollo y tests) se usa fakeredis en memoria.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

TTL_HISTORIAL = 24 * 3600
TTL_PENDIENTE = 30 * 60
TTL_RIEGOS = 180 * 24 * 3600
MAX_MENSAJES = 40


def crear_redis(url: str | None):
    if url:
        import redis

        return redis.Redis.from_url(url, decode_responses=True, socket_timeout=5)
    import fakeredis

    return fakeredis.FakeRedis(decode_responses=True)


class Memoria:
    def __init__(self, r):
        self.r = r

    def ping(self) -> bool:
        try:
            return bool(self.r.ping())
        except Exception:  # noqa: BLE001
            return False

    # --- historial ---
    def historial(self, sesion: str) -> list[dict]:
        crudo = self.r.get(f"hv:hist:{sesion}")
        return json.loads(crudo) if crudo else []

    def guardar_historial(self, sesion: str, mensajes: list[dict]) -> None:
        # El historial solo se agrega al final (nunca se edita), porque los bloques de
        # razonamiento del modelo dependen de que la conversación no cambie. Cuando supera
        # MAX_MENSAJES, el agente empieza una conversación nueva en el siguiente turno.
        self.r.set(f"hv:hist:{sesion}", json.dumps(mensajes, ensure_ascii=False), ex=TTL_HISTORIAL)

    # --- pendiente ---
    def guardar_pendiente(self, sesion: str, datos: dict) -> str:
        accion_id = uuid.uuid4().hex[:12]
        self.r.set(
            f"hv:pend:{sesion}", json.dumps({**datos, "accion_id": accion_id}, ensure_ascii=False), ex=TTL_PENDIENTE
        )
        return accion_id

    def pendiente(self, sesion: str) -> dict | None:
        crudo = self.r.get(f"hv:pend:{sesion}")
        return json.loads(crudo) if crudo else None

    def borrar_pendiente(self, sesion: str) -> None:
        self.r.delete(f"hv:pend:{sesion}")

    # --- riegos ---
    def agregar_riego(self, sesion: str, riego: dict) -> dict:
        registro = {**riego, "id": uuid.uuid4().hex[:10], "creado": datetime.now(UTC).isoformat(timespec="seconds")}
        clave = f"hv:riegos:{sesion}"
        self.r.rpush(clave, json.dumps(registro, ensure_ascii=False))
        self.r.expire(clave, TTL_RIEGOS)
        return registro

    def riegos(self, sesion: str, planta: str | None = None) -> list[dict]:
        todos = [json.loads(x) for x in self.r.lrange(f"hv:riegos:{sesion}", 0, -1)]
        if planta:
            p = planta.strip().lower()
            todos = [x for x in todos if p in x["planta"].lower() or x["planta"].lower() in p]
        return sorted(todos, key=lambda x: (x["fecha"], x["creado"]))
