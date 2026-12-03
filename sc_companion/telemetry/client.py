"""Cliente de telemetría: se conecta al servidor gRPC del juego."""

from __future__ import annotations

import logging
import threading
import time

import grpc

from ..config import METHOD_TELEMETRY_STREAM, Endpoint
from .decoder import decode_frame
from .state import TelemetrySnapshot

log = logging.getLogger(__name__)


class TelemetryClient:
    """Hilo que mantiene el stream de telemetría y un snapshot consultable."""

    def __init__(self, endpoint: Endpoint):
        self.endpoint = endpoint
        self._lock = threading.Lock()
        self._snapshot = TelemetrySnapshot()
        self._halt = threading.Event()
        self._channel: grpc.Channel | None = None
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="sc-telemetry"
        )

    # -- API pública ---------------------------------------------------------
    def start(self) -> None:
        if not self._thread.is_alive():
            self._thread.start()

    def stop(self) -> None:
        self._halt.set()
        channel = self._channel
        if channel is not None:
            try:
                channel.close()
            except Exception:  # noqa: BLE001 - cierre best-effort
                pass
        if self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def snapshot(self) -> TelemetrySnapshot:
        with self._lock:
            return self._snapshot.copy()

    # -- Interno -------------------------------------------------------------
    def _set_disconnected(self, error: str | None) -> None:
        with self._lock:
            self._snapshot.connected = False
            self._snapshot.error = error

    def _run(self) -> None:
        backoff = 1.0
        while not self._halt.is_set():
            try:
                channel = grpc.insecure_channel(self.endpoint.address)
                self._channel = channel
                stream = channel.unary_stream(
                    METHOD_TELEMETRY_STREAM,
                    request_serializer=lambda payload: payload,
                    response_deserializer=lambda payload: payload,
                )
                with self._lock:
                    self._snapshot.connected = True
                    self._snapshot.error = None
                backoff = 1.0

                for raw in stream(b""):
                    if self._halt.is_set():
                        break
                    self._handle_frame(raw)
                if not self._halt.is_set():
                    self._set_disconnected("stream finalizado")
            except grpc.RpcError as exc:  # incluye canal caído
                details = exc.details() if hasattr(exc, "details") else str(exc)
                self._set_disconnected(f"gRPC: {details}")
            except Exception as exc:  # noqa: BLE001 - mantener el hilo vivo
                self._set_disconnected(f"{type(exc).__name__}: {exc}")
            finally:
                if self._channel is not None:
                    try:
                        self._channel.close()
                    except Exception:  # noqa: BLE001
                        pass
                    self._channel = None

            if self._halt.wait(backoff):
                break
            backoff = min(backoff * 2.0, 15.0)

    def _handle_frame(self, raw: bytes) -> None:
        try:
            with self._lock:
                decode_frame(raw, self._snapshot)
                self._snapshot.frames += 1
                self._snapshot.last_update = time.monotonic()
                self._snapshot.connected = True
                self._snapshot.error = None
        except Exception as exc:  # noqa: BLE001 - frame corrupto: ignorar
            log.debug("frame no decodable (%s): %s", len(raw), exc)
