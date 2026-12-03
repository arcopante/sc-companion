"""Utilidades mínimas de Protocol Buffers (wire format).

Permiten leer y escribir mensajes sin depender de un `.proto` generado, de
modo que la app resista cambios de esquema entre parches del juego.
"""

from __future__ import annotations

import struct
from typing import Iterator

WIRE_VARINT = 0
WIRE_64BIT = 1
WIRE_LENGTH = 2
WIRE_32BIT = 5


# --- Codificación -----------------------------------------------------------
def encode_varint(value: int) -> bytes:
    """Codifica un entero sin signo como varint."""
    if value < 0:
        raise ValueError("varint no admite negativos")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def encode_tag(field_number: int, wire_type: int) -> bytes:
    return encode_varint((field_number << 3) | wire_type)


def encode_string(field_number: int, value: str) -> bytes:
    data = value.encode("utf-8")
    return encode_tag(field_number, WIRE_LENGTH) + encode_varint(len(data)) + data


def encode_int(field_number: int, value: int) -> bytes:
    return encode_tag(field_number, WIRE_VARINT) + encode_varint(value)


# --- Decodificación ---------------------------------------------------------
def read_varint(buf: bytes, offset: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while True:
        if offset >= len(buf):
            raise ValueError("varint truncado")
        byte = buf[offset]
        offset += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result, offset
        shift += 7
        if shift > 63:
            raise ValueError("varint demasiado largo")


def iter_fields(buf: bytes) -> Iterator[tuple[int, int, object]]:
    """Itera (field_number, wire_type, value) de un mensaje."""
    offset = 0
    size = len(buf)
    while offset < size:
        key, offset = read_varint(buf, offset)
        field_number = key >> 3
        wire_type = key & 0x07
        if wire_type == WIRE_VARINT:
            value, offset = read_varint(buf, offset)
        elif wire_type == WIRE_64BIT:
            if offset + 8 > size:
                raise ValueError("fixed64 truncado")
            value = buf[offset : offset + 8]
            offset += 8
        elif wire_type == WIRE_LENGTH:
            length, offset = read_varint(buf, offset)
            if offset + length > size:
                raise ValueError("campo length-delimited truncado")
            value = buf[offset : offset + length]
            offset += length
        elif wire_type == WIRE_32BIT:
            if offset + 4 > size:
                raise ValueError("fixed32 truncado")
            value = buf[offset : offset + 4]
            offset += 4
        else:
            raise ValueError(f"wire type no soportado: {wire_type}")
        yield field_number, wire_type, value


def find_submessage(buf: bytes, field_number: int) -> bytes | None:
    """Devuelve el último submensaje length-delimited con ese número."""
    found = None
    for number, wire_type, value in iter_fields(buf):
        if number == field_number and wire_type == WIRE_LENGTH:
            found = value  # type: ignore[assignment]
    return found  # type: ignore[return-value]


def find_float(buf: bytes, field_number: int, default: float = 0.0) -> float:
    """Devuelve el último float (fixed32) con ese número."""
    value = find_float_opt(buf, field_number)
    return default if value is None else value


def find_float_opt(buf: bytes, field_number: int) -> float | None:
    """Como :func:`find_float`, pero ``None`` si el campo no está presente."""
    result = None
    for number, wire_type, value in iter_fields(buf):
        if number == field_number and wire_type == WIRE_32BIT:
            result = struct.unpack("<f", value)[0]  # type: ignore[arg-type]
    return result


def find_bool_opt(buf: bytes, field_number: int) -> bool | None:
    """Devuelve el último bool (varint) con ese número."""
    result = None
    for number, wire_type, value in iter_fields(buf):
        if number == field_number and wire_type == WIRE_VARINT:
            result = bool(value)
    return result


def find_string(buf: bytes, field_number: int) -> str | None:
    """Devuelve el último string (length-delimited) con ese número."""
    raw = find_submessage(buf, field_number)
    return raw.decode("utf-8", "replace") if raw is not None else None


def find_int(buf: bytes, field_number: int, default: int = 0) -> int:
    result = default
    for number, wire_type, value in iter_fields(buf):
        if number == field_number and wire_type == WIRE_VARINT:
            result = value  # type: ignore[assignment]
    return result
