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


class DecoderExpandedTests(unittest.TestCase):
    def test_extended_vehicle_fields(self) -> None:
        gauge = _f32(1, 1.5) + _f32(2, 4.0)
        boost = (
            encode_int(1, 1)
            + _f32(2, 0.5)
            + _f32(3, 0.8)
            + encode_int(4, 1)
        )
        instruments = (
            _f32(1, 123.0)
            + _f32(2, 0.62)
            + _f32(3, 0.31)
            + _msg(4, gauge)
            + _msg(5, boost)
            + _f32(6, 1234.0)
            + _f32(7, 100.0)
            + _f32(8, -3.5)
            + _f32(9, 0.9)
            + _f32(10, 270.0)
        )
        flight_state = encode_int(1, 1) + encode_int(2, 1) + encode_int(3, 0)
        flight = _msg(1, flight_state) + _msg(3, instruments)
        power = _msg(1, b"") + _msg(2, b"")
        shields = _f32(1, 0.75)
        hull = _f32(1, 80.0) + _f32(2, 100.0)
        state = (
            encode_string(1, "Hornet")
            + encode_string(2, "ANVL_Hornet")
            + encode_string(3, "Anvil")
            + encode_string(4, "Fighter")
            + _msg(8, flight)
            + _msg(9, power)
            + _msg(10, shields)
            + _msg(11, hull)
        )
        raw = _msg(3, _msg(2, state))

        snap = TelemetrySnapshot()
        decode_frame(raw, snap)
        v = snap.vehicle
        self.assertEqual(v.name, "Hornet")
        self.assertEqual(v.manufacturer, "Anvil")
        self.assertEqual(v.vehicle_type, "Fighter")
        self.assertAlmostEqual(v.hydrogen_fuel, 0.62, places=3)
        self.assertAlmostEqual(v.boost_output or 0.0, 0.5, places=3)
        self.assertAlmostEqual(v.boost_reserves or 0.0, 0.8, places=3)
        self.assertTrue(v.boost_engaged)
        self.assertAlmostEqual(v.altitude or 0.0, 1234.0, places=3)
        self.assertAlmostEqual(v.radar_altitude or 0.0, 100.0, places=3)
        self.assertAlmostEqual(v.vertical_speed or 0.0, -3.5, places=3)
        self.assertAlmostEqual(v.atmospheric_density or 0.0, 0.9, places=3)
        self.assertAlmostEqual(v.heading or 0.0, 270.0, places=3)
        self.assertTrue(v.landed)
        self.assertTrue(v.gear)
        self.assertFalse(v.vtol)
        self.assertEqual(v.power_groups, ["powerplants", "engines"])
        self.assertAlmostEqual(v.shields_level or 0.0, 0.75, places=3)
        self.assertAlmostEqual(v.health_current or 0.0, 80.0, places=3)

    def test_extended_actor_fields(self) -> None:
        vitals = (
            _msg(1, _f32(1, 90.0) + _f32(2, 100.0))
            + _msg(2, _f32(1, 95.0) + _f32(2, 100.0))
            + _msg(3, _f32(1, 40.0) + _f32(2, 100.0))
            + _f32(6, 72.0)
        )
        actor_state = (
            encode_string(1, "EVA")
            + encode_string(2, "Pilot")
            + encode_string(3, "Seat 1")
            + encode_int(4, 250000)
        )
        actor = _msg(1, vitals) + _msg(2, actor_state)
        raw = _msg(6, actor)

        snap = TelemetrySnapshot()
        decode_frame(raw, snap)
        p = snap.player
        self.assertAlmostEqual(p.oxygen_current or 0.0, 95.0, places=3)
        self.assertAlmostEqual(p.hunger_current or 0.0, 40.0, places=3)
        self.assertAlmostEqual(p.heart_rate or 0.0, 72.0, places=3)
        self.assertEqual(p.locomotion, "EVA")
        self.assertEqual(p.crew_role, "Pilot")
        self.assertEqual(p.seat_name, "Seat 1")
        self.assertEqual(p.uec_balance, 250000)

    def test_absent_optional_fields_stay_none(self) -> None:
        raw = _msg(3, _msg(2, _msg(8, _msg(3, _f32(1, 10.0)))))
        snap = TelemetrySnapshot()
        decode_frame(raw, snap)
        self.assertAlmostEqual(snap.vehicle.speed, 10.0, places=3)
        self.assertIsNone(snap.vehicle.altitude)
        self.assertIsNone(snap.vehicle.shields_level)
        self.assertIsNone(snap.player.oxygen_current)


if __name__ == "__main__":
    unittest.main()
