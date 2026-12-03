"""Punto de entrada de la aplicación (CLI + Qt)."""

from __future__ import annotations

import argparse
import logging
import sys

from PySide6.QtWidgets import QApplication

from ..config import APP_NAME, APP_VERSION, DEFAULT_HOST, DEFAULT_PORT, Endpoint
from ..telemetry.actions import ActionClient, MockActionClient
from ..telemetry.client import TelemetryClient
from .button_bar import ButtonBar


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description="Companion para Star Citizen: telemetría oficial y barra de acciones.",
    )
    parser.add_argument("--host", default=DEFAULT_HOST, help="Host del gRPC (defecto 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Puerto del gRPC (defecto 2942)")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Modo desarrollo: no conecta al juego, simula las acciones.",
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="Log detallado.")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {APP_VERSION}")
    return parser


def run(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    endpoint = Endpoint(host=args.host, port=args.port)

    telemetry: TelemetryClient | None = None
    if args.mock:
        actions = MockActionClient()
        logging.getLogger(__name__).info("Modo MOCK activado (sin juego).")
    else:
        actions = ActionClient(endpoint)
        telemetry = TelemetryClient(endpoint)
        telemetry.start()

    window = ButtonBar(telemetry, actions, mock=args.mock)
    window.show()

    app.aboutToQuit.connect(actions.close)
    if telemetry is not None:
        app.aboutToQuit.connect(telemetry.stop)

    return app.exec()


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
