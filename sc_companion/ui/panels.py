"""Ventanas auxiliares del companion: energía, componentes y marcadores.

Son ventanas frameless independientes, igual que el HUD: se mueven arrastrando
y se cierran con su propio botón ✕ (las oculta, sin cerrar la app).
"""

from __future__ import annotations

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .drag import DraggableWindow
from .format import (
    fraction_percent,
    percent_text,
    ratio_percent,
    ratio_text,
    switch_text,
)
from .style import HUD_STYLE

CAPTION_WIDTH = 58

# Los grupos de energía llegan con el nombre del esquema; aquí van en español.
POWER_LABELS = {
    "powerplants": "Reactores",
    "engines": "Motores",
    "weapons": "Armas",
    "coolers": "Refrigeradores",
    "lifeSupport": "Soporte vital",
    "gravityGenerators": "Generadores grav.",
    "sensors": "Sensores",
    "shieldGenerators": "Gen. de escudos",
    "shieldEmitters": "Emis. de escudos",
}


class ListPanel(DraggableWindow, QWidget):
    """Ventana frameless con una lista de filas (etiqueta + valor)."""

    def __init__(self, title: str, telemetry=None, mock: bool = False):
        super().__init__()
        self.telemetry = telemetry
        self.mock = mock

        self.setWindowTitle(f"sc-companion · {title}")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedWidth(300)

        self._build(title)
        self.setStyleSheet(HUD_STYLE)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self.refresh()

    # -- Construcción --------------------------------------------------------
    def _build(self, title: str) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        panel = QFrame()
        panel.setObjectName("hudPanel")
        outer.addWidget(panel)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(8)

        titles = QVBoxLayout()
        titles.setSpacing(0)
        self._title = QLabel(title)
        self._title.setObjectName("hudName")
        self._subtitle = QLabel("")
        self._subtitle.setObjectName("hudSubtitle")
        titles.addWidget(self._title)
        titles.addWidget(self._subtitle)
        header.addLayout(titles, 1)

        close_button = QPushButton("✕")
        close_button.setObjectName("hudQuit")
        close_button.setFixedSize(22, 22)
        close_button.setToolTip("Ocultar esta ventana")
        close_button.clicked.connect(self.hide)
        header.addWidget(close_button, 0, Qt.AlignTop)
        layout.addLayout(header)

        self._rows_layout = QVBoxLayout()
        self._rows_layout.setSpacing(4)
        layout.addLayout(self._rows_layout)

        self._widgets: list[tuple[QWidget, QLabel, QLabel]] = []
        self.install_drag_targets(panel)

    # -- Visibilidad ---------------------------------------------------------
    def showEvent(self, event) -> None:  # noqa: N802 - API Qt
        super().showEvent(event)
        self._timer.start(300)
        self.refresh()

    def hideEvent(self, event) -> None:  # noqa: N802 - API Qt
        super().hideEvent(event)
        self._timer.stop()

    # -- Datos ---------------------------------------------------------------
    def _snapshot(self):
        """Snapshot actual, o ``None`` si no hay juego conectado."""
        if self.mock or self.telemetry is None:
            return None
        return self.telemetry.snapshot()

    def rows(self) -> list[tuple[str, str]]:
        """Filas a mostrar: (etiqueta, valor)."""
        raise NotImplementedError

    def subtitle(self) -> str:
        """Línea secundaria bajo el título."""
        return ""

    def refresh(self) -> None:
        self._subtitle.setText(self.subtitle())
        self._fill(self.rows())

    def _fill(self, rows: list[tuple[str, str]]) -> None:
        while len(self._widgets) < len(rows):
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(8)

            caption = QLabel("")
            caption.setObjectName("hudCaption")
            caption.setFixedWidth(CAPTION_WIDTH)
            value = QLabel("—")
            value.setObjectName("hudData")
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

            layout.addWidget(caption)
            layout.addStretch(1)
            layout.addWidget(value)
            self._rows_layout.addWidget(row)
            self.install_drag_targets(row)
            self._widgets.append((row, caption, value))

        for index, (row, caption, value) in enumerate(self._widgets):
            if index < len(rows):
                text, amount = rows[index]
                caption.setText(text)
                value.setText(amount)
                row.setVisible(True)
            else:
                row.setVisible(False)
        self.adjustSize()


class PowerPanel(ListPanel):
    """Sistemas de energía de la nave."""

    def __init__(self, telemetry=None, mock: bool = False):
        super().__init__("Energía", telemetry, mock)

    def rows(self) -> list[tuple[str, str]]:
        snap = self._snapshot()
        if snap is None:
            return []
        rows = []
        for system in snap.vehicle.power_systems:
            rows.append((POWER_LABELS.get(system.name, system.name), _power_value(system)))
        return rows

    def subtitle(self) -> str:
        snap = self._snapshot()
        if snap is None:
            return "sin datos"
        return snap.vehicle.name or "nave sin identificar"


class ComponentsPanel(ListPanel):
    """Sistemas y componentes de la nave que expone la telemetría."""

    def __init__(self, telemetry=None, mock: bool = False):
        super().__init__("Componentes", telemetry, mock)

    def rows(self) -> list[tuple[str, str]]:
        snap = self._snapshot()
        if snap is None:
            return []
        v = snap.vehicle
        return [
            ("Escudos", percent_text(v.shields_level)),
            ("Casco", ratio_text(v.health_current, v.health_max) or "—"),
            ("Boost", _boost_text(v)),
            ("Combustible H₂", percent_text(v.hydrogen_fuel)),
            ("Combustible QT", percent_text(v.quantum_fuel)),
            ("Tren", switch_text(v.gear, "Desplegado", "Recogido", "—")),
            ("VTOL", switch_text(v.vtol, "Activo", "Inactivo", "—")),
            ("En tierra", switch_text(v.landed, "Sí", "No", "—")),
        ]

    def subtitle(self) -> str:
        snap = self._snapshot()
        if snap is None:
            return "sin datos"
        return snap.vehicle.name or "nave sin identificar"


class PlaceholderPanel(ListPanel):
    """Marcador de una función todavía sin implementar."""

    def __init__(self, title: str, telemetry=None, mock: bool = False):
        super().__init__(title, telemetry, mock)

    def rows(self) -> list[tuple[str, str]]:
        return []

    def subtitle(self) -> str:
        return "pendiente"


# --- Utilidades -------------------------------------------------------------
def _power_value(system) -> str:
    """Estado de un sistema de energía: carga, on/off o desconocido."""
    percent = None
    if system.current is not None:
        percent = ratio_percent(system.current, system.maximum)
        if percent is None:
            percent = fraction_percent(system.current)
    if system.enabled is not None and percent is not None:
        return f"{'ON' if system.enabled else 'OFF'} {percent:.0f}%"
    if percent is not None:
        return f"{percent:.0f}%"
    if system.enabled is not None:
        return "ON" if system.enabled else "OFF"
    return "—"


def _boost_text(vehicle) -> str:
    """Boost: estado y reservas."""
    state = switch_text(vehicle.boost_engaged, "Activo", "Inactivo", "—")
    reserves = percent_text(vehicle.boost_reserves)
    if reserves in ("—", "0%"):
        return state
    return f"{state} · {reserves}"
