"""Volcado legible del wire format, para depurar el esquema del juego.

Uso típico: con el juego en marcha, ``python -m sc_companion --probe`` imprime
la estructura del primer frame. Sirve para confirmar los números de campo
marcados como *inferidos* en ``config.py``.
"""

from __future__ import annotations

import struct

from .wire import WIRE_32BIT, WIRE_64BIT, WIRE_LENGTH, WIRE_VARINT, iter_fields

_MAX_DEPTH = 8


def describe(buf: bytes, prefix: str = "", depth: int = 0) -> list[str]:
    """Devuelve líneas ``campo: valor`` de un mensaje Protobuf."""
    lines: list[str] = []
    if depth > _MAX_DEPTH:
        return [f"{prefix}… (profundidad máxima)"]

    try:
        fields = list(iter_fields(buf))
    except ValueError as exc:
        return [f"{prefix}<mensaje inválido: {exc}>"]

    for number, wire_type, value in fields:
        label = f"{prefix}{number}"
        if wire_type == WIRE_VARINT:
            lines.append(f"{label} (varint) = {value}")
        elif wire_type == WIRE_32BIT:
            float_value = struct.unpack("<f", value)[0]  # type: ignore[arg-type]
            int_value = struct.unpack("<i", value)[0]  # type: ignore[arg-type]
            if _looks_like_float(float_value):
                lines.append(f"{label} (float) = {float_value:g}")
            else:
                lines.append(f"{label} (fixed32) = {int_value}")
        elif wire_type == WIRE_64BIT:
            bytes_value = value  # type: ignore[assignment]
            lines.append(f"{label} (fixed64) = {bytes_value.hex()}")
        elif wire_type == WIRE_LENGTH:
            raw = value  # type: ignore[assignment]
            text = _as_text(raw)
            if text is not None:
                lines.append(f"{label} (string) = {text!r}")
                continue
            nested = describe(raw, prefix=f"{label}.", depth=depth + 1)
            if nested and not nested[0].startswith(f"{label}.<"):
                lines.append(f"{label} (mensaje, {len(raw)} bytes)")
                lines.extend(nested)
            else:
                lines.append(f"{label} (bytes) = {raw[:32].hex()}")
        else:
            lines.append(f"{label} (wire {wire_type}) = {value!r}")
    return lines


def _looks_like_float(value: float) -> bool:
    import math

    if not math.isfinite(value):
        return False
    return abs(value) < 1e12


def _as_text(raw: bytes) -> str | None:
    if not raw:
        return ""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if all(32 <= ord(ch) < 127 or ch in "\t\n\r" for ch in text):
        return text
    return None
