"""Cliente de acciones: invoca TriggerGameAction y ListTriggerableActions."""

from __future__ import annotations

import logging

import grpc

from ..config import (
    ACTION_NAME_FIELD,
    HOLD_MS_FIELD,
    METHOD_LIST_TRIGGERABLE_ACTIONS,
    METHOD_TRIGGER_GAME_ACTION,
    Endpoint,
)
from ..protocol.wire import (
    WIRE_LENGTH,
    encode_int,
    encode_string,
    iter_fields,
)

log = logging.getLogger(__name__)

_IDENTITY = lambda payload: payload  # noqa: E731 - serializador identidad


class ActionClient:
    """Envía acciones al juego por el canal gRPC local.

    Usa el wire format directamente (sin stubs) para no depender de un .proto
    generado. Los números de campo de ``TriggerGameActionRequest`` son una
    aproximación; ajústalos en ``config.py`` si el juego no responde.
    """

    def __init__(self, endpoint: Endpoint):
        self.endpoint = endpoint
        # None = sin comprobar, True = el juego acepta acciones, False = no las
        # implementa (por ejemplo, Star Citizen 4.x: llegaron en 5.0).
        self.supported: bool | None = None
        self._warned = False
        self._channel = grpc.insecure_channel(endpoint.address)
        self._trigger = self._channel.unary_unary(
            METHOD_TRIGGER_GAME_ACTION,
            request_serializer=_IDENTITY,
            response_deserializer=_IDENTITY,
        )
        self._list = self._channel.unary_unary(
            METHOD_LIST_TRIGGERABLE_ACTIONS,
            request_serializer=_IDENTITY,
            response_deserializer=_IDENTITY,
        )

    def probe(self, timeout: float = 2.0) -> bool | None:
        """Comprueba si el juego implementa la API de acciones.

        Devuelve ``False`` solo cuando el servidor responde ``UNIMPLEMENTED``
        (versiones anteriores a 5.0). Si no se puede contactar, deja el estado
        como desconocido para reintentarlo cuando arranque el juego.
        """
        if self.supported is not None:
            return self.supported
        try:
            self._list(b"", timeout=timeout)
        except grpc.RpcError as exc:
            if exc.code() == grpc.StatusCode.UNIMPLEMENTED:
                self._mark_unsupported()
            return self.supported
        else:
            self.supported = True
        return self.supported

    def trigger(self, action_name: str, hold_ms: int = 0) -> bool:
        if self.supported is False:
            return False
        payload = encode_string(ACTION_NAME_FIELD, action_name)
        if hold_ms > 0:
            payload += encode_int(HOLD_MS_FIELD, hold_ms)
        try:
            self._trigger(payload, timeout=3.0)
            self.supported = True
            return True
        except grpc.RpcError as exc:
            if exc.code() == grpc.StatusCode.UNIMPLEMENTED:
                self._mark_unsupported()
                return False
            details = exc.details() if hasattr(exc, "details") else str(exc)
            log.warning("acción %r falló: %s", action_name, details)
            return False

    def _mark_unsupported(self) -> None:
        self.supported = False
        if not self._warned:
            self._warned = True
            log.warning(
                "El juego no implementa la API de acciones (llegó en Star Citizen "
                "5.0); los comandos no están disponibles en esta versión."
            )

    def list_actions(self) -> list[str]:
        try:
            raw = self._list(b"", timeout=3.0)
        except grpc.RpcError as exc:
            details = exc.details() if hasattr(exc, "details") else str(exc)
            log.warning("ListTriggerableActions falló: %s", details)
            return []
        return extract_strings(raw)

    def close(self) -> None:
        try:
            self._channel.close()
        except Exception:  # noqa: BLE001
            pass


class MockActionClient:
    """Sustituto de desarrollo: registra las acciones sin enviarlas."""

    def __init__(self) -> None:
        self.triggered: list[tuple[str, int]] = []
        self.supported: bool | None = True

    def probe(self, timeout: float = 2.0) -> bool | None:
        return self.supported

    def trigger(self, action_name: str, hold_ms: int = 0) -> bool:
        self.triggered.append((action_name, hold_ms))
        log.info("[mock] acción: %s (hold=%s)", action_name, hold_ms)
        return True

    def list_actions(self) -> list[str]:
        return []

    def close(self) -> None:
        pass


def extract_strings(buf: bytes, depth: int = 0) -> list[str]:
    """Heurística: recoge strings legibles de la respuesta de acciones."""
    out: list[str] = []
    try:
        for _number, wire_type, value in iter_fields(buf):
            if wire_type != WIRE_LENGTH:
                continue
            if depth < 4:
                nested = extract_strings(value, depth + 1)  # type: ignore[arg-type]
                if nested:
                    out.extend(nested)
                    continue
            try:
                text = value.decode("utf-8")  # type: ignore[union-attr]
            except UnicodeDecodeError:
                continue
            if text and all(32 <= ord(ch) < 127 or ch in "\t\n\r" for ch in text):
                out.append(text)
    except Exception:  # noqa: BLE001 - respuesta inesperada
        pass

    seen: set[str] = set()
    unique: list[str] = []
    for item in out:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique
