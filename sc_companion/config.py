"""Constantes de configuración y números de campo del protocolo."""

from __future__ import annotations

from dataclasses import dataclass

APP_NAME = "sc-companion"
APP_VERSION = "0.2.0"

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
VSTATE_MANUFACTURER = 3
VSTATE_TYPE = 4
VSTATE_FLIGHT = 8
VSTATE_POWER = 9          # inferido (experimental)
VSTATE_SHIELDS = 10       # inferido (experimental)
VSTATE_HEALTH = 11        # inferido (experimental)

# state -> flight
FLIGHT_STATE = 1          # inferido (experimental)
FLIGHT_INSTRUMENTS = 3
FLIGHT_STATE_LANDED = 1
FLIGHT_STATE_GEAR = 2
FLIGHT_STATE_VTOL = 3

# state -> flight -> instruments (1-4 confirmados; 5-10 inferidos)
INSTR_SPEED = 1
INSTR_HYDROGEN = 2
INSTR_QUANTUM = 3
INSTR_GMETER = 4
INSTR_BOOST = 5
INSTR_ALTITUDE = 6
INSTR_RADAR_ALTITUDE = 7
INSTR_VERTICAL_SPEED = 8
INSTR_ATMOSPHERIC_DENSITY = 9
INSTR_HEADING = 10

# boost (mensaje)
BOOST_ENGAGED = 1
BOOST_OUTPUT = 2
BOOST_RESERVES = 3
BOOST_CRITICAL = 4

# shields (mensaje): level float; faces = 2 (repetido, estructura desconocida)
SHIELDS_LEVEL = 1
SHIELDS_FACES = 2

# actor -> vitals (health=1 confirmado; resto inferido)
VITALS_OXYGEN = 2
VITALS_HUNGER = 3
VITALS_THIRST = 4
VITALS_BODY_TEMPERATURE = 5
VITALS_HEART_RATE = 6

# actor -> state
ACTOR_STATE = 2
ACTOR_STATE_LOCOMOTION = 1
ACTOR_STATE_CREW_ROLE = 2
ACTOR_STATE_SEAT = 3
ACTOR_STATE_UEC = 4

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
