"""Decodificación de un frame de TelemetryStreamResponse.

Función pura y tolerante: si un campo no está presente, se conserva el valor
anterior del snapshot. No lanza por campos ausentes; el llamador captura
errores de frames corruptos.
"""

from __future__ import annotations

from ..config import (
    ACTOR_VITALS,
    FLIGHT_INSTRUMENTS,
    GAUGE_CURRENT,
    GAUGE_MAX,
    INSTR_GMETER,
    INSTR_HYDROGEN,
    INSTR_QUANTUM,
    INSTR_SPEED,
    RESP_ACTOR,
    RESP_VEHICLE,
    VEHICLE_STATE,
    VITALS_HEALTH,
    VSTATE_CLASS,
    VSTATE_FLIGHT,
    VSTATE_NAME,
)
from ..protocol.wire import find_float, find_string, find_submessage
from .state import TelemetrySnapshot


def decode_frame(raw: bytes, snap: TelemetrySnapshot) -> None:
    """Actualiza ``snap`` con los campos conocidos de un frame."""
    _decode_vehicle(raw, snap)
    _decode_actor(raw, snap)


def _decode_vehicle(raw: bytes, snap: TelemetrySnapshot) -> None:
    vehicle = find_submessage(raw, RESP_VEHICLE)
    if vehicle is None:
        return

    state = find_submessage(vehicle, VEHICLE_STATE)
    if state is None:
        return

    name = find_string(state, VSTATE_NAME)
    if name:
        snap.vehicle.name = name
    class_name = find_string(state, VSTATE_CLASS)
    if class_name:
        snap.vehicle.class_name = class_name

    flight = find_submessage(state, VSTATE_FLIGHT)
    if flight is None:
        return
    instruments = find_submessage(flight, FLIGHT_INSTRUMENTS)
    if instruments is None:
        return

    snap.vehicle.speed = find_float(instruments, INSTR_SPEED)
    snap.vehicle.hydrogen_fuel = find_float(instruments, INSTR_HYDROGEN)
    snap.vehicle.quantum_fuel = find_float(instruments, INSTR_QUANTUM)

    gauge = find_submessage(instruments, INSTR_GMETER)
    if gauge is not None:
        snap.vehicle.g_current = find_float(gauge, GAUGE_CURRENT)
        snap.vehicle.g_max = find_float(gauge, GAUGE_MAX)


def _decode_actor(raw: bytes, snap: TelemetrySnapshot) -> None:
    actor = find_submessage(raw, RESP_ACTOR)
    if actor is None:
        return

    vitals = find_submessage(actor, ACTOR_VITALS)
    if vitals is None:
        return

    health = find_submessage(vitals, VITALS_HEALTH)
    if health is None:
        return

    snap.player.health_current = find_float(health, GAUGE_CURRENT)
    snap.player.health_max = find_float(health, GAUGE_MAX)
