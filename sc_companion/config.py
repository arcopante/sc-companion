"""Constantes de configuración y números de campo del protocolo."""

from __future__ import annotations

from dataclasses import dataclass

APP_NAME = "sc-companion"
APP_VERSION = "0.1.0"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 2942

# --- Métodos gRPC -----------------------------------------------------------
SERVICE = "sc.game.telemetry.v1.GameTelemetryService"
METHOD_TELEMETRY_STREAM = f"/{SERVICE}/TelemetryStream"
METHOD_LIST_TRIGGERABLE_ACTIONS = f"/{SERVICE}/ListTriggerableActions"
METHOD_TRIGGER_GAME_ACTION = f"/{SERVICE}/TriggerGameAction"

# --- TelemetryStreamResponse ------------------------------------------------
# Números confirmados por ingeniería inversa de la comunidad.
RESP_ACTOR = 6
RESP_VEHICLE = 3

# actor -> vitals -> health (Gauge)
ACTOR_VITALS = 1
VITALS_HEALTH = 1
GAUGE_CURRENT = 1
GAUGE_MAX = 2

# vehicle -> state
VEHICLE_STATE = 2
VSTATE_NAME = 1
VSTATE_CLASS = 2
VSTATE_FLIGHT = 8

# state -> flight -> instruments
FLIGHT_INSTRUMENTS = 3
INSTR_SPEED = 1
INSTR_HYDROGEN = 2
INSTR_QUANTUM = 3
INSTR_GMETER = 4

# --- TriggerGameActionRequest ----------------------------------------------
# Números de campo "best-effort": confírmalos con el .proto generado por
# sc_make_proto si `TriggerGameAction` no responde como esperas.
ACTION_NAME_FIELD = 1
HOLD_MS_FIELD = 2


@dataclass(frozen=True)
class Endpoint:
    """Dirección del servidor gRPC local que expone el juego."""

    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT

    @property
    def address(self) -> str:
        return f"{self.host}:{self.port}"
