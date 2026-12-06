"""Punto de entrada de la aplicación (CLI + Qt)."""

from __future__ import annotations

import argparse
import logging
import sys

import grpc
from PySide6.QtWidgets import QApplication

from ..config import (
    APP_NAME,
    APP_VERSION,
    DEFAULT_HOST,
    DEFAULT_PORT,
    METHOD_TELEMETRY_STREAM,
    Endpoint,
)
from ..protocol.dump import describe
from ..telemetry.actions import ActionClient, MockActionClient
from ..telemetry.client import TelemetryClient
from .button_bar import ButtonBar
from .hud import HudPanel
from .messages import MessageLog, MessagePanel
from .panels import ComponentsPanel, PlaceholderPanel, PowerPanel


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
    parser.add_argument(
        "--no-hud",
        action="store_true",
        help="Arranca solo con la barra (el HUD se puede abrir desde ella).",
    )
    parser.add_argument(
        "--probe",
        action="store_true",
        help="Vuelca la estructura del primer frame de telemetría y sale.",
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

    endpoint = Endpoint(host=args.host, port=args.port)

    if args.probe:
        return probe(endpoint)

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    if app.platformName() == "wayland":
        logging.getLogger(__name__).info(
            "Sesión Wayland: el compositor decide la posición de las ventanas y "
            "QWidget.move() no tiene efecto. El arrastre se delega en el compositor "
            "(startSystemMove); si no respondiera, ejecuta con QT_QPA_PLATFORM=xcb "
            "para usar XWayland."
        )

    telemetry: TelemetryClient | None = None
    if args.mock:
        actions = MockActionClient()
        logging.getLogger(__name__).info("Modo MOCK activado (sin juego).")
    else:
        actions = ActionClient(endpoint)
        telemetry = TelemetryClient(endpoint)
        telemetry.start()

    # En 4.x el juego solo expone telemetría: los comandos llegaron en 5.0.
    # Se comprueba una vez para desactivar los botones con un aviso claro.
    actions_supported = actions.probe()

    hud = HudPanel(telemetry, mock=args.mock)
    log = MessageLog()
    windows = {
        "hud": hud,
        "messages": MessagePanel(log),
        "power": PowerPanel(telemetry, mock=args.mock),
        "components": ComponentsPanel(telemetry, mock=args.mock),
        "mining": PlaceholderPanel("Minería", telemetry, mock=args.mock),
        "salvage": PlaceholderPanel("Salvage", telemetry, mock=args.mock),
        "scanner": PlaceholderPanel("Escáner", telemetry, mock=args.mock),
    }
    window = ButtonBar(
        telemetry,
        actions,
        mock=args.mock,
        hud=hud,
        windows=windows,
        log=log,
        actions_supported=actions_supported,
    )

    window.show()
    if not args.no_hud:
        hud.show()
    _place_windows(app, window, hud, windows)

    app.aboutToQuit.connect(actions.close)
    if telemetry is not None:
        app.aboutToQuit.connect(telemetry.stop)

    return app.exec()


def _place_windows(
    app: QApplication,
    bar: ButtonBar,
    hud: HudPanel,
    windows: dict[str, object],
) -> None:
    """Coloca la barra abajo al centro y las ventanas auxiliares a la derecha."""
    screen = app.primaryScreen()
    if screen is None:
        return
    area = screen.availableGeometry()

    bar.adjustSize()
    bar.move(
        area.center().x() - bar.width() // 2,
        area.bottom() - bar.height() - 24,
    )

    hud.adjustSize()
    hud.move(
        area.right() - hud.width() - 24,
        area.top() + 24,
    )

    # El registro de mensajes se abre centrado, encima de la barra.
    messages = windows.get("messages")
    if messages is not None:
        messages.adjustSize()
        messages.move(
            area.center().x() - messages.width() // 2,
            area.bottom() - bar.height() - messages.sizeHint().height() - 48,
        )

    # Debajo del HUD, en columna, para que no se tapen entre ellas.
    y = hud.y() + hud.sizeHint().height() + 12
    for name in ("power", "components", "mining", "salvage", "scanner"):
        panel = windows.get(name)
        if panel is None:
            continue
        panel.adjustSize()
        panel.move(area.right() - panel.width() - 24, y)
        y += panel.sizeHint().height() + 12


def probe(endpoint: Endpoint) -> int:
    """Imprime el árbol de campos del primer frame recibido."""
    print(f"Conectando a {endpoint.address} …", flush=True)
    channel = grpc.insecure_channel(endpoint.address)
    stream = channel.unary_stream(
        METHOD_TELEMETRY_STREAM,
        request_serializer=lambda payload: payload,
        response_deserializer=lambda payload: payload,
    )
    try:
        for raw in stream(b""):
            print("\n".join(describe(raw)))
            return 0
    except grpc.RpcError as exc:
        details = exc.details() if hasattr(exc, "details") else str(exc)
        print(f"No se pudo leer telemetría: {details}", file=sys.stderr)
        print(
            "Comprueba que el juego está abierto y la telemetría activada "
            "(user.cfg o GRPC_CLIENT_SERVER_ENABLED).",
            file=sys.stderr,
        )
        return 1
    except KeyboardInterrupt:
        return 130
    finally:
        channel.close()
    print("El stream terminó sin frames.", file=sys.stderr)
    return 1


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
