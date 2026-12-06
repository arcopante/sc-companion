"""Decodificación de un frame de TelemetryStreamResponse.

Función pura y tolerante: si un campo no está presente, se conserva el valor
anterior del snapshot. No lanza por campos ausentes; el llamador captura
errores de frames corruptos.

Los campos marcados como *inferidos* proceden del orden de declaración del
esquema comunitario (``read_data.txt``); se validan con ``--probe`` sobre una
partida real. Si un campo no aparece, se deja como ``None`` y el HUD lo omite.
"""

from __future__ import annotations

import logging
import struct
from dataclasses import fields

from ..config import (
    ACTOR_STATE,
    ACTOR_STATE_CREW_ROLE,
    ACTOR_STATE_LOCOMOTION,
    ACTOR_STATE_SEAT,
    ACTOR_STATE_UEC,
    ACTOR_VITALS,
    BOOST_CRITICAL,
    BOOST_ENGAGED,
    BOOST_OUTPUT,
    BOOST_RESERVES,
    FLIGHT_INSTRUMENTS,
    FLIGHT_STATE,
    FLIGHT_STATE_GEAR,
    FLIGHT_STATE_LANDED,
    FLIGHT_STATE_VTOL,
    GAUGE_CURRENT,
    GAUGE_MAX,
    INSTR_ALTITUDE,
    INSTR_ATMOSPHERIC_DENSITY,
    INSTR_BOOST,
    INSTR_GMETER,
    INSTR_HEADING,
    INSTR_HYDROGEN,
    INSTR_QUANTUM,
    INSTR_RADAR_ALTITUDE,
    INSTR_SPEED,
    INSTR_VERTICAL_SPEED,
    RESP_ACTOR,
    RESP_VEHICLE,
    SHIELDS_LEVEL,
    VEHICLE_STATE,
    VITALS_BODY_TEMPERATURE,
    VITALS_HEALTH,
    VITALS_HEART_RATE,
    VITALS_HUNGER,
    VITALS_OXYGEN,
    VITALS_THIRST,
    VSTATE_CLASS,
    VSTATE_FLIGHT,
    VSTATE_HEALTH,
    VSTATE_MANUFACTURER,
    VSTATE_NAME,
    VSTATE_POWER,
    VSTATE_SHIELDS,
    VSTATE_TYPE,
)
from ..protocol.wire import (
    WIRE_LENGTH,
    find_bool_opt,
    find_float_opt,
    find_int,
    find_string,
    find_submessage,
    iter_fields,
)
from .state import PowerSystem, TelemetrySnapshot

log = logging.getLogger(__name__)

# Nombres de los grupos de energía en el orden del esquema comunitario.
_POWER_GROUPS = {
    1: "powerplants",
    2: "engines",
    3: "weapons",
    4: "coolers",
    5: "lifeSupport",
    6: "gravityGenerators",
    7: "sensors",
    8: "shieldGenerators",
    9: "shieldEmitters",
}


def decode_frame(raw: bytes, snap: TelemetrySnapshot) -> None:
    """Actualiza ``snap`` con los campos conocidos de un frame."""
    _decode_vehicle(raw, snap)
    _decode_actor(raw, snap)


# --- Utilidades -------------------------------------------------------------
def _gauge(buf: bytes, field: int) -> tuple[float | None, float | None]:
    """Lee un mensaje ``Gauge`` (current/max) o un float suelto."""
    sub = find_submessage(buf, field)
    if sub is not None:
        current = find_float_opt(sub, GAUGE_CURRENT)
        maximum = find_float_opt(sub, GAUGE_MAX)
        if current is not None or maximum is not None:
            return current, maximum
    direct = find_float_opt(buf, field)
    if direct is not None:
        return direct, None
    return None, None


def _set(target, attribute: str, value) -> None:
    """Asigna solo si el campo vino en el frame y está declarado en el snapshot.

    Validar contra los campos del dataclass evita que un número de campo mal
    inferido cree atributos dinámicos: eso rompía ``TelemetrySnapshot.copy()``
    con un ``TypeError`` en cada refresco de la interfaz.
    """
    if value is None:
        return
    if attribute not in _declared_fields(target):
        key = (type(target).__name__, attribute)
        if key not in _WARNED_FIELDS:
            _WARNED_FIELDS.add(key)
            log.warning(
                "campo %r no existe en %s: se ignora (revisa los números de campo)",
                attribute,
                type(target).__name__,
            )
        return
    setattr(target, attribute, value)


_DECLARED_FIELDS: dict[type, frozenset[str]] = {}
_WARNED_FIELDS: set[tuple[str, str]] = set()


def _declared_fields(target) -> frozenset[str]:
    cls = type(target)
    names = _DECLARED_FIELDS.get(cls)
    if names is None:
        names = frozenset(item.name for item in fields(cls))
        _DECLARED_FIELDS[cls] = names
    return names


# --- Nave -------------------------------------------------------------------
def _decode_vehicle(raw: bytes, snap: TelemetrySnapshot) -> None:
    vehicle = find_submessage(raw, RESP_VEHICLE)
    if vehicle is None:
        return

    state = find_submessage(vehicle, VEHICLE_STATE)
    if state is None:
        return

    v = snap.vehicle
    _set(v, "name", find_string(state, VSTATE_NAME))
    _set(v, "class_name", find_string(state, VSTATE_CLASS))
    _set(v, "manufacturer", find_string(state, VSTATE_MANUFACTURER))
    _set(v, "vehicle_type", find_string(state, VSTATE_TYPE))

    _decode_power(state, v)
    _decode_shields(state, v)
    _decode_vehicle_health(state, v)

    flight = find_submessage(state, VSTATE_FLIGHT)
    if flight is None:
        return

    _decode_flight_state(flight, v)

    instruments = find_submessage(flight, FLIGHT_INSTRUMENTS)
    if instruments is None:
        return

    _decode_instruments(instruments, v)


def _decode_instruments(instruments: bytes, v) -> None:
    speed = find_float_opt(instruments, INSTR_SPEED)
    _set(v, "speed", speed)
    _set(v, "hydrogen_fuel", find_float_opt(instruments, INSTR_HYDROGEN))
    _set(v, "quantum_fuel", find_float_opt(instruments, INSTR_QUANTUM))

    g_current, g_max = _gauge(instruments, INSTR_GMETER)
    _set(v, "g_current", g_current)
    _set(v, "g_max", g_max)

    boost = find_submessage(instruments, INSTR_BOOST)
    if boost is not None:
        _set(v, "boost_engaged", find_bool_opt(boost, BOOST_ENGAGED))
        _set(v, "boost_output", find_float_opt(boost, BOOST_OUTPUT))
        _set(v, "boost_reserves", find_float_opt(boost, BOOST_RESERVES))
        _set(v, "boost_critical", find_bool_opt(boost, BOOST_CRITICAL))

    _set(v, "altitude", find_float_opt(instruments, INSTR_ALTITUDE))
    _set(v, "radar_altitude", find_float_opt(instruments, INSTR_RADAR_ALTITUDE))
    _set(v, "vertical_speed", find_float_opt(instruments, INSTR_VERTICAL_SPEED))
    _set(v, "atmospheric_density", find_float_opt(instruments, INSTR_ATMOSPHERIC_DENSITY))
    _set(v, "heading", find_float_opt(instruments, INSTR_HEADING))


def _decode_flight_state(flight: bytes, v) -> None:
    state = find_submessage(flight, FLIGHT_STATE)
    if state is None:
        return
    landed = find_bool_opt(state, FLIGHT_STATE_LANDED)
    _set(v, "landed", landed)
    _set(v, "gear", find_bool_opt(state, FLIGHT_STATE_GEAR))
    _set(v, "vtol", find_bool_opt(state, FLIGHT_STATE_VTOL))


def _decode_power(state: bytes, v) -> None:
    power = find_submessage(state, VSTATE_POWER)
    if power is None:
        return
    systems: list[PowerSystem] = []
    for number, wire_type, value in iter_fields(power):
        if wire_type != WIRE_LENGTH or number not in _POWER_GROUPS:
            continue
        systems.append(PowerSystem(name=_POWER_GROUPS[number], **_read_power_state(value)))
    if systems:
        v.power_systems = systems
        v.power_groups = [system.name for system in systems]


def _read_power_state(buf: bytes) -> dict:
    """Lee el estado de un sistema de energía (tolerante al esquema).

    El esquema comunitario no está publicado: el grupo puede traer el estado
    on/off como varint en el campo 1 o la carga como floats en 1 y 2. Se leen
    ambas formas y lo que no venga se queda como ``None``.
    """
    data: dict = {}
    for number, wire_type, value in iter_fields(buf):
        if number == 1 and wire_type == WIRE_VARINT:
            data["enabled"] = bool(value)
        elif number == 1 and wire_type == WIRE_32BIT:
            data["current"] = struct.unpack("<f", value)[0]  # type: ignore[arg-type]
        elif number == 2 and wire_type == WIRE_32BIT:
            data["maximum"] = struct.unpack("<f", value)[0]  # type: ignore[arg-type]
    return data


def _decode_shields(state: bytes, v) -> None:
    shields = find_submessage(state, VSTATE_SHIELDS)
    if shields is not None:
        _set(v, "shields_level", find_float_opt(shields, SHIELDS_LEVEL))
        return
    # Algunas versiones podrían exponer el nivel como float directo.
    _set(v, "shields_level", find_float_opt(state, VSTATE_SHIELDS))


def _decode_vehicle_health(state: bytes, v) -> None:
    current, maximum = _gauge(state, VSTATE_HEALTH)
    _set(v, "health_current", current)
    _set(v, "health_max", maximum)


# --- Personaje --------------------------------------------------------------
def _decode_actor(raw: bytes, snap: TelemetrySnapshot) -> None:
    actor = find_submessage(raw, RESP_ACTOR)
    if actor is None:
        return

    p = snap.player
    _decode_actor_state(actor, p)

    vitals = find_submessage(actor, ACTOR_VITALS)
    if vitals is None:
        return

    current, maximum = _gauge(vitals, VITALS_HEALTH)
    _set(p, "health_current", current)
    _set(p, "health_max", maximum)

    _set_actor_gauge(p, "oxygen", vitals, VITALS_OXYGEN)
    _set_actor_gauge(p, "hunger", vitals, VITALS_HUNGER)
    _set_actor_gauge(p, "thirst", vitals, VITALS_THIRST)
    # La temperatura corporal puede llegar como Gauge o como float suelto; el
    # snapshot guarda un único valor (el actual).
    temperature, _temperature_max = _gauge(vitals, VITALS_BODY_TEMPERATURE)
    _set(p, "body_temperature", temperature)
    _set(p, "heart_rate", find_float_opt(vitals, VITALS_HEART_RATE))


def _set_actor_gauge(player, prefix: str, vitals: bytes, field: int) -> None:
    current, maximum = _gauge(vitals, field)
    _set(player, f"{prefix}_current", current)
    if maximum is not None:
        _set(player, f"{prefix}_max", maximum)


def _decode_actor_state(actor: bytes, p) -> None:
    state = find_submessage(actor, ACTOR_STATE)
    if state is None:
        return
    _set(p, "locomotion", find_string(state, ACTOR_STATE_LOCOMOTION))
    _set(p, "crew_role", find_string(state, ACTOR_STATE_CREW_ROLE))
    _set(p, "seat_name", find_string(state, ACTOR_STATE_SEAT))
    balance = find_int(state, ACTOR_STATE_UEC, default=-1)
    if balance >= 0:
        p.uec_balance = balance
