"""Barra de botones principal de sc-companion."""

from __future__ import annotations

import json
import logging
from importlib import resources

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..config import APP_NAME
from .drag import DraggableWindow
from .messages import MessageLog
from .style import STYLE

log = logging.getLogger(__name__)


def load_action_groups() -> list[dict]:
    """Carga los grupos de botones desde los datos del paquete."""
    resource = resources.files("sc_companion.data").joinpath("default_actions.json")
    with resource.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data.get("groups", [])


class ButtonBar(DraggableWindow, QWidget):
    """Ventana compacta con la barra de acciones.

    El modo overlay (frameless, siempre visible) se aplica en todas las
    plataformas; en Wayland el compositor puede ignorar el "siempre encima",
    por lo que la ventana sigue siendo independiente y arrastrable.
    """

    def __init__(
        self,
        telemetry,
        actions,
        mock: bool = False,
        hud=None,
        windows: dict[str, QWidget] | None = None,
        log: MessageLog | None = None,
        actions_supported: bool | None = None,
    ):
        super().__init__()
        self.telemetry = telemetry
        self.actions = actions
        self.mock = mock
        self._actions_supported = actions_supported
        self._action_buttons: list[QPushButton] = []
        self.hud = hud
        self._log = log if log is not None else MessageLog()
        self._last_status: str | None = None
        # Ventanas que abren los botones internos (HUD, energía, componentes…).
        self.windows = dict(windows or {})
        if hud is not None:
            self.windows.setdefault("hud", hud)

        self.setObjectName("root")
        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        # Las ventanas Qt::Tool no llevan WA_QuitOnClose: sin esto, cerrar la barra
        # no emite lastWindowClosed y la app se queda viva con el HUD abierto.
        self.setAttribute(Qt.WA_QuitOnClose, True)

        self._build()
        if actions_supported is False:
            self._log.add(
                "Comandos desactivados: este juego no implementa la API de "
                "acciones (requiere Star Citizen 5.0+)"
            )
        self.resize(self.sizeHint())

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh_status)
        self._timer.start(250)
        self._refresh_status()

    # -- Construcción --------------------------------------------------------
    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        panel = QFrame()
        panel.setObjectName("panel")
        outer.addWidget(panel)

        row = QHBoxLayout(panel)
        row.setContentsMargins(10, 8, 10, 8)
        row.setSpacing(8)

        self._messages_button = QPushButton("💬\nMensajes")
        self._messages_button.setObjectName("action")
        self._messages_button.setMinimumWidth(62)
        self._messages_button.setFixedHeight(46)
        self._messages_button.setToolTip("Ver el registro de mensajes")
        self._messages_button.clicked.connect(lambda: self._internal("messages"))
        row.addWidget(self._messages_button)
        row.addWidget(self._separator())

        for index, group in enumerate(load_action_groups()):
            if index:
                row.addWidget(self._separator())
            row.addWidget(self._build_group(group))

        row.addStretch(1)

        quit_button = QPushButton("✕")
        quit_button.setObjectName("quit")
        quit_button.setFixedSize(26, 26)
        quit_button.setToolTip("Cerrar sc-companion")
        quit_button.clicked.connect(self.close)
        row.addWidget(quit_button)

        self.install_drag_targets(panel)

        self.setStyleSheet(STYLE)

    def _separator(self) -> QFrame:
        line = QFrame()
        line.setObjectName("sep")
        line.setFrameShape(QFrame.VLine)
        line.setFixedWidth(1)
        return line

    def _build_group(self, group: dict) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        title = QLabel(group.get("name", ""))
        title.setObjectName("group")
        layout.addWidget(title)

        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        for spec in group.get("buttons", []):
            buttons.addWidget(self._build_button(spec))
        layout.addLayout(buttons)
        return container

    def _build_button(self, spec: dict) -> QPushButton:
        icon = spec.get("icon", "")
        label = spec.get("label", "")
        caption = f"{icon}\n{label}" if icon else label

        button = QPushButton(caption)
        button.setObjectName("action")
        button.setMinimumWidth(62)
        button.setFixedHeight(46)
        button.setToolTip(label)

        action = spec.get("action")
        internal = spec.get("internal")
        hold_ms = int(spec.get("hold_ms", 0))

        if action:
            self._action_buttons.append(button)
            button.clicked.connect(
                lambda _checked=False, a=action, h=hold_ms: self._trigger(a, h)
            )
            if self._actions_supported is False:
                self._disable_action_button(button)
        elif internal:
            button.clicked.connect(
                lambda _checked=False, i=internal: self._internal(i)
            )
        else:
            button.setEnabled(False)
        return button

    # -- Comportamiento ------------------------------------------------------
    def _trigger(self, action_name: str, hold_ms: int) -> None:
        if self._actions_supported is False:
            self._disable_actions()
            return
        ok = self.actions.trigger(action_name, hold_ms)
        if getattr(self.actions, "supported", None) is False:
            self._disable_actions()
            return
        self._flash("✔" if ok else "✖", action_name)

    def _disable_action_button(self, button: QPushButton) -> None:
        button.setEnabled(False)
        tip = button.toolTip()
        if "5.0" not in tip:
            button.setToolTip(f"{tip} · requiere Star Citizen 5.0+")

    def _disable_actions(self) -> None:
        """Marca los comandos como no disponibles y avisa una sola vez."""
        first = self._actions_supported is not False
        self._actions_supported = False
        for button in self._action_buttons:
            self._disable_action_button(button)
        if first:
            self._log.add(
                "Comandos no disponibles: este juego no implementa la API de "
                "acciones (requiere Star Citizen 5.0+)"
            )

    def _internal(self, name: str) -> None:
        window = self.windows.get(name)
        if window is None:
            self._flash("•", f"{name} (pendiente)")
            return
        visible = not window.isVisible()
        window.setVisible(visible)
        if visible:
            window.raise_()
        # Abrir el propio registro no se anota en él (sería ruido).
        if name != "messages":
            self._flash("•", f"{name} {'visible' if visible else 'oculto'}")

    def _flash(self, prefix: str, text: str) -> None:
        self._log.add(f"{prefix} {text}")

    def _set_status(self, text: str) -> None:
        """Registra el estado solo cuando cambia (no en cada refresco)."""
        if text == self._last_status:
            return
        self._last_status = text
        self._log.add(text)
        self._messages_button.setToolTip(f"Ver mensajes · {text}")

    def _refresh_status(self) -> None:
        if self.mock or self.telemetry is None:
            self._set_status("MOCK · sin juego")
            return

        snap = self.telemetry.snapshot()
        if not snap.connected:
            self._set_status(f"Sin conexión · {snap.error or '2942'}")
            return

        vehicle = snap.vehicle
        parts = ["Conectado"]
        if vehicle.name:
            parts.append(vehicle.name)
        self._set_status(" · ".join(parts))

    # -- Teclado -------------------------------------------------------------
    def keyPressEvent(self, event) -> None:  # noqa: N802 - API Qt
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802 - API Qt
        super().closeEvent(event)
        # La barra es la ventana principal: cerrarla termina la app. El HUD es una
        # ventana Qt::Tool que puede seguir visible, así que no fiamos la salida a
        # la heurística de lastWindowClosed: pedimos el cierre explícitamente.
        app = QApplication.instance()
        if app is not None:
            app.quit()
