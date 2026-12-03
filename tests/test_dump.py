"""Pruebas del volcado de campos (--probe)."""

from __future__ import annotations

import struct
import unittest

from sc_companion.protocol.dump import describe
from sc_companion.protocol.wire import encode_int, encode_string, encode_varint


def _msg(field: int, payload: bytes) -> bytes:
    return encode_varint((field << 3) | 2) + encode_varint(len(payload)) + payload


def _f32(field: int, value: float) -> bytes:
    return encode_varint((field << 3) | 5) + struct.pack("<f", value)


class DumpTests(unittest.TestCase):
    def test_describe_message(self) -> None:
        raw = encode_string(1, "Hornet") + _f32(2, 12.5) + encode_int(3, 7)
        lines = describe(raw)
        self.assertIn("1 (string) = 'Hornet'", lines)
        self.assertIn("2 (float) = 12.5", lines)
        self.assertIn("3 (varint) = 7", lines)

    def test_describe_nested(self) -> None:
        raw = _msg(2, _msg(3, _f32(1, 1.5)))
        lines = describe(raw)
        self.assertTrue(any(line.startswith("2 (mensaje") for line in lines))
        self.assertTrue(any(line.startswith("2.3 (mensaje") for line in lines))
        self.assertIn("2.3.1 (float) = 1.5", lines)

    def test_describe_invalid(self) -> None:
        lines = describe(b"\x0a\x05\x00")
        self.assertTrue(lines[0].startswith("<mensaje inválido"))


if __name__ == "__main__":
    unittest.main()
