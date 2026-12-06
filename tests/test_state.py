"""Pruebas del snapshot: decodificación tolerante y ``copy()`` robusto."""

from __future__ import annotations

import struct
import unittest

from sc_companion.protocol.wire import encode_varint
from sc_companion.telemetry.decoder import _set, decode_frame
from sc_companion.telemetry.state import TelemetrySnapshot


def _msg(field: int, payload: bytes) -> bytes:
    """Mensaje anidado (length-delimited)."""
    return encode_varint((field << 3) | 2) + encode_varint(len(payload)) + payload


def _f32(field: int, value: float) -> bytes:
    """Campo float (fixed32)."""
    return encode_varint((field << 3) | 5) + struct.pack("<f", value)


def _actor_with_vitals(vitals: bytes) -> bytes:
    return _msg(6, _msg(1, vitals))  # RESP_ACTOR=6, ACTOR_VITALS=1


class BodyTemperatureTests(unittest.TestCase):
    """Regresión: el decodificador escribía ``body_temperature_current``."""

    def test_gauge_fills_declared_field(self) -> None:
        vitals = _msg(5, _f32(1, 36.6) + _f32(2, 40.0))  # VITALS_BODY_TEMPERATURE=5
        snap = TelemetrySnapshot()
        decode_frame(_actor_with_vitals(vitals), snap)

        self.assertAlmostEqual(snap.player.body_temperature or 0.0, 36.6, places=3)
        self.assertFalse(hasattr(snap.player, "body_temperature_current"))
        self.assertFalse(hasattr(snap.player, "body_temperature_max"))

    def test_plain_float_fills_declared_field(self) -> None:
        vitals = _f32(5, 37.2)
        snap = TelemetrySnapshot()
        decode_frame(_actor_with_vitals(vitals), snap)
        self.assertAlmostEqual(snap.player.body_temperature or 0.0, 37.2, places=3)

    def test_copy_does_not_raise(self) -> None:
        vitals = _msg(5, _f32(1, 36.6) + _f32(2, 40.0))
        snap = TelemetrySnapshot()
        decode_frame(_actor_with_vitals(vitals), snap)

        copied = snap.copy()  # antes: TypeError en cada refresco de la interfaz
        self.assertAlmostEqual(copied.player.body_temperature or 0.0, 36.6, places=3)


class ToleranceTests(unittest.TestCase):
    def test_unknown_field_is_ignored_and_warned(self) -> None:
        snap = TelemetrySnapshot()
        with self.assertLogs("sc_companion.telemetry.decoder", level="WARNING") as logs:
            _set(snap.player, "campo_inventado", 1.0)

        self.assertFalse(hasattr(snap.player, "campo_inventado"))
        self.assertIn("campo_inventado", logs.output[0])

    def test_declared_field_is_assigned(self) -> None:
        snap = TelemetrySnapshot()
        _set(snap.vehicle, "speed", 123.0)
        self.assertEqual(snap.vehicle.speed, 123.0)

    def test_none_is_not_assigned(self) -> None:
        snap = TelemetrySnapshot()
        snap.vehicle.speed = 55.0
        _set(snap.vehicle, "speed", None)
        self.assertEqual(snap.vehicle.speed, 55.0)

    def test_copy_ignores_dynamic_attributes(self) -> None:
        snap = TelemetrySnapshot()
        snap.player.inventado = 42  # algo externo creó un atributo no declarado

        copied = snap.copy()
        self.assertFalse(hasattr(copied.player, "inventado"))


if __name__ == "__main__":
    unittest.main()
