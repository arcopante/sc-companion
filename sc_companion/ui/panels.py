"""Ventanas auxiliares del companion: energía, componentes y marcadores.

Son ventanas frameless independientes, igual que el HUD: se mueven arrastrando
y se cierran con su propio botón ✕ (las oculta, sin cerrar la app).
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, QTimer, Qt
from PySide6.QtGui import QColor, QPainter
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


class SegmentBar(QWidget):
    """Barra vertical de segmentos, al estilo del MFD de energía del juego."""

    def __init__(self, color: str, segments: int = 10, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self._segments = segments
        self._fraction: float | None = None
        self.setFixedSize(30, 150)

    def set_fraction(self, percent: float | None) -> None:
        self._fraction = (
            None if percent is None else max(0.0, min(100.0, percent)) / 100.0
        )
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - API Qt
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        gap = 3.0
        height = (self.height() - gap * (self._segments - 1)) / self._segments
        filled = 0 if self._fraction is None else round(self._fraction * self._segments)

        for index in range(self._segments):
            rect = QRectF(0, index * (height + gap), self.width(), height)
            # Los segmentos se llenan de abajo arriba, como en el juego.
            active = index >= self._segments - filled
            painter.setBrush(self._color if active else QColor(255, 255, 255, 28))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(rect, 2.5, 2.5)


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

        self.build_extra(layout)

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

    def build_extra(self, layout) -> None:
        """Gancho para añadir widgets propios entre la cabecera y las filas."""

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
    """Reparto de energía de la nave, al estilo del MFD Power Management.

    La API no documenta los pips del reparto (escudos/armas/motores); se usan las
    cargas que sí traiga cada sistema y se muestra ``—`` cuando no llega el dato.
    """

    _BAR_SYSTEMS = (
        ("shields", "ESCUDOS", ("shieldGenerators", "shieldEmitters"), "#38bdf8"),
        ("weapons", "ARMAS", ("weapons",), "#f87171"),
        ("engines", "MOTORES", ("engines",), "#34d399"),
    )
    _BAR_NAMES = {name for _, _, names, _ in _BAR_SYSTEMS for name in names}

    def __init__(self, telemetry=None, mock: bool = False):
        super().__init__("Power Management", telemetry, mock)
        self.setFixedWidth(330)

    # -- Construcción --------------------------------------------------------
    def build_extra(self, layout) -> None:
        output_row = QHBoxLayout()
        output_row.setSpacing(8)
        caption = QLabel("OUTPUT")
        caption.setObjectName("hudCaption")
        self._output = QLabel("—")
        self._output.setObjectName("hudName")
        output_row.addWidget(caption)
        output_row.addStretch(1)
        output_row.addWidget(self._output)
        layout.addLayout(output_row)

        bars = QHBoxLayout()
        bars.setSpacing(16)
        self._bars: dict[str, SegmentBar] = {}
        self._bar_values: dict[str, QLabel] = {}
        for key, label, _names, color in self._BAR_SYSTEMS:
            column = QVBoxLayout()
            column.setSpacing(4)
            bar = SegmentBar(color)
            self._bars[key] = bar
            column.addWidget(bar, 0, Qt.AlignHCenter)

            title = QLabel(label)
            title.setObjectName("hudCaption")
            title.setAlignment(Qt.AlignCenter)
            value = QLabel("—")
            value.setObjectName("hudData")
            value.setAlignment(Qt.AlignCenter)
            column.addWidget(title)
            column.addWidget(value)
            self._bar_values[key] = value
            bars.addLayout(column)
        bars.addStretch(1)
        layout.addLayout(bars)

        self._empty = QLabel("Sin datos de energía del juego")
        self._empty.setObjectName("hudSubtitle")
        self._empty.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._empty)

    # -- Datos ---------------------------------------------------------------
    def refresh(self) -> None:
        snap = self._snapshot()
        systems = list(snap.vehicle.power_systems) if snap else []
        self._subtitle.setText(self.subtitle())

        by_name: dict[str, list] = {}
        for system in systems:
            by_name.setdefault(system.name, []).append(system)

        for key, _label, names, _color in self._BAR_SYSTEMS:
            matches = [system for name in names for system in by_name.get(name, [])]
            self._bars[key].set_fraction(_combined_fraction(matches))
            self._bar_values[key].setText(_bar_text(matches))

        current = [s.current for s in systems if s.current is not None]
        maximum = [s.maximum for s in systems if s.maximum is not None]
        if current:
            total = sum(current)
            top = sum(maximum) if maximum else 0.0
            self._output.setText(
                ratio_text(total, top) if top else f"{total:,.0f}".replace(",", ".")
            )
        else:
            self._output.setText("—")

        self._fill(self.rows())
        has_data = any(_system_fraction(system) is not None for system in systems)
        self._empty.setText(
            "Sin datos de energía del juego"
            if not systems
            else "El juego no envía el reparto de energía"
        )
        self._empty.setVisible(not has_data)

    def rows(self) -> list[tuple[str, str]]:
        snap = self._snapshot()
        if snap is None:
            return []
        return [
            (POWER_LABELS.get(system.name, system.name), _power_value(system))
            for system in snap.vehicle.power_systems
            if system.name not in self._BAR_NAMES
        ]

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


def _system_fraction(system) -> float | None:
    """Carga de un sistema en porcentaje, o su estado on/off si no hay números."""
    if system.current is not None:
        percent = ratio_percent(system.current, system.maximum)
        if percent is None:
            percent = fraction_percent(system.current)
        return percent
    if system.enabled is not None:
        return 100.0 if system.enabled else 0.0
    return None


def _combined_fraction(systems) -> float | None:
    values = [_system_fraction(system) for system in systems]
    values = [value for value in values if value is not None]
    if not values:
        return None
    return sum(values) / len(values)


def _bar_text(systems) -> str:
    if not systems:
        return "—"
    if len(systems) == 1:
        return _power_value(systems[0])
    values = [_system_fraction(system) for system in systems]
    values = [value for value in values if value is not None]
    if not values:
        return "—"
    return f"{sum(values) / len(values):.0f}%"


def _boost_text(vehicle) -> str:
    """Boost: estado y reservas."""
    state = switch_text(vehicle.boost_engaged, "Activo", "Inactivo", "—")
    reserves = percent_text(vehicle.boost_reserves)
    if reserves in ("—", "0%"):
        return state
    return f"{state} · {reserves}"
