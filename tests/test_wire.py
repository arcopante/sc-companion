"""Pruebas del wire format y del decodificador de telemetría."""

from __future__ import annotations

import struct
import unittest

from sc_companion.protocol.wire import (
    encode_int,
    encode_string,
    encode_varint,
    find_int,
    find_string,
    iter_fields,
    read_varint,
)
from sc_companion.telemetry.decoder import decode_frame
from sc_companion.telemetry.state import TelemetrySnapshot


def _msg(field: int, payload: bytes) -> bytes:
    """Mensaje anidado (length-delimited)."""
    return encode_varint((field << 3) | 2) + encode_varint(len(payload)) + payload


def _f32(field: int, value: float) -> bytes:
    """Campo float (fixed32)."""
    return encode_varint((field << 3) | 5) + struct.pack("<f", value)


class WireTests(unittest.TestCase):
    def test_varint_roundtrip(self) -> None:
        for value in (0, 1, 127, 128, 300, 16384, 2**32):
            data = encode_varint(value)
            self.assertEqual(read_varint(data, 0), (value, len(data)))

    def test_string_roundtrip(self) -> None:
        data = encode_string(1, "Hola")
        self.assertEqual(find_string(data, 1), "Hola")

    def test_int_roundtrip(self) -> None:
        data = encode_int(2, 300)
        self.assertEqual(find_int(data, 2), 300)

    def test_malformed_raises(self) -> None:
        with self.assertRaises(ValueError):
            list(iter_fields(b"\x0a\x05\x00"))

    def test_vehicle_frame(self) -> None:
        gauge = _f32(1, 1.5) + _f32(2, 4.0)
        instruments = (
            _f32(1, 123.0)
            + _f32(2, 50.0)
            + _f32(3, 80.0)
            + _msg(4, gauge)
        )
        flight = _msg(3, instruments)
        state = (
            encode_string(1, "Hornet")
            + encode_string(2, "ANVL_Hornet")
            + _msg(8, flight)
        )
        vehicle = _msg(2, state)
        raw = _msg(3, vehicle)

        snap = TelemetrySnapshot()
        decode_frame(raw, snap)
        self.assertEqual(snap.vehicle.name, "Hornet")
        self.assertEqual(snap.vehicle.class_name, "ANVL_Hornet")
        self.assertAlmostEqual(snap.vehicle.speed, 123.0, places=3)
        self.assertAlmostEqual(snap.vehicle.hydrogen_fuel, 50.0, places=3)
        self.assertAlmostEqual(snap.vehicle.quantum_fuel, 80.0, places=3)
        self.assertAlmostEqual(snap.vehicle.g_current, 1.5, places=3)
        self.assertAlmostEqual(snap.vehicle.g_max, 4.0, places=3)

    def test_actor_health(self) -> None:
        health = _f32(1, 90.0) + _f32(2, 100.0)
        vitals = _msg(1, health)
        actor = _msg(1, vitals)
        raw = _msg(6, actor)

        snap = TelemetrySnapshot()
        decode_frame(raw, snap)
        self.assertAlmostEqual(snap.player.health_current, 90.0, places=3)
        self.assertAlmostEqual(snap.player.health_max, 100.0, places=3)


if __name__ == "__main__":
    unittest.main()
