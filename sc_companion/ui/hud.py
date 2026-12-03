"""HUD de telemetría ampliado (ventana flotante)."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .style import HUD_STYLE

_CAPTION_WIDTH = 58


class GaugeRow(QWidget):
    """Fila etiqueta + barra + valor."""

    def __init__(self, caption: str, color: str, parent=None):
        super().__init__(parent)
        self._color = color

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self._caption = QLabel(caption)
        self._caption.setObjectName("hudCaption")
        self._caption.setFixedWidth(_CAPTION_WIDTH)

        self._bar = QProgressBar()
        self._bar.setObjectName("hudBar")
        self._bar.setRange(0, 100)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(8)
        self._bar.setStyleSheet(
            f"QProgressBar#hudBar::chunk {{ background-color: {color}; "
            "border-radius: 4px; }"
        )

        self._value = QLabel("—")
        self._value.setObjectName("hudValue")
        self._value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._value.setFixedWidth(52)

        layout.addWidget(self._caption)
        layout.addWidget(self._bar, 1)
        layout.addWidget(self._value)

    def set_value(self, percent: float | None, text: str) -> None:
        if percent is None:
            self.setVisible(False)
            return
        self.setVisible(True)
        clamped = max(0.0, min(100.0, percent))
        self._bar.setValue(round(clamped))
        self._value.setText(text)
        self._bar.setToolTip(f"{text} ({clamped:.0f}%)")


class HudPanel(QWidget):
    """Panel compacto con estado de nave y jugador."""

    _INFO_ROWS = (
        ("G", "g"),
        ("ALT", "altitude"),
        ("R-ALT", "radar_altitude"),
        ("V/S", "vertical_speed"),
        ("HDG", "heading"),
        ("ATM", "atmospheric_density"),
    )

    def __init__(self, telemetry, mock: bool = False):
        super().__init__()
        self.telemetry = telemetry
        self.mock = mock
        self._drag_pos: QPoint | None = None

        self.setWindowTitle("sc-companion · HUD")
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedWidth(360)

        self._build()
        self.setStyleSheet(HUD_STYLE)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(200)
        self.refresh()

    # -- Construcción --------------------------------------------------------
    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        panel = QFrame()
        panel.setObjectName("hudPanel")
        outer.addWidget(panel)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.setSpacing(8)

        # Cabecera
        header = QHBoxLayout()
        header.setSpacing(8)

        self._dot = QLabel("●")
        self._dot.setObjectName("hudDot")
        header.addWidget(self._dot)

        titles = QVBoxLayout()
        titles.setSpacing(0)
        self._name = QLabel("Sin nave")
        self._name.setObjectName("hudName")
        self._subtitle = QLabel("")
        self._subtitle.setObjectName("hudSubtitle")
        titles.addWidget(self._name)
        titles.addWidget(self._subtitle)
        header.addLayout(titles, 1)

        close_button = QPushButton("✕")
        close_button.setObjectName("hudQuit")
        close_button.setFixedSize(22, 22)
        close_button.setToolTip("Ocultar HUD (se puede reabrir desde la barra)")
        close_button.clicked.connect(self.hide)
        header.addWidget(close_button, 0, Qt.AlignTop)
        layout.addLayout(header)

        # Velocidad
        speed_row = QHBoxLayout()
        speed_row.setSpacing(6)
        self._speed = QLabel("0")
        self._speed.setObjectName("hudSpeed")
        unit = QLabel("m/s")
        unit.setObjectName("hudUnit")
        speed_row.addWidget(self._speed)
        speed_row.addWidget(unit, 0, Qt.AlignBottom)
        speed_row.addStretch(1)
        self._flight_state = QLabel("")
        self._flight_state.setObjectName("hudBadge")
        speed_row.addWidget(self._flight_state, 0, Qt.AlignVCenter)
        layout.addLayout(speed_row)

        # Barras
        self._gauges = {
            "hydrogen": GaugeRow("H₂", "#4cc2ff"),
            "quantum": GaugeRow("QT", "#a78bfa"),
            "shields": GaugeRow("SHLD", "#38bdf8"),
            "hull": GaugeRow("CASCO", "#f59e0b"),
            "boost": GaugeRow("BOOST", "#34d399"),
            "health": GaugeRow("VIDA", "#ef4444"),
            "oxygen": GaugeRow("O₂", "#22d3ee"),
        }
        for gauge in self._gauges.values():
            layout.addWidget(gauge)

        # Rejilla de datos
        grid = QGridLayout()
        grid.setContentsMargins(0, 2, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(2)
        self._info: dict[str, tuple[QLabel, QLabel]] = {}
        for index, (caption, key) in enumerate(self._INFO_ROWS):
            caption_label = QLabel(caption)
            caption_label.setObjectName("hudCaption")
            caption_label.setFixedWidth(_CAPTION_WIDTH)
            value_label = QLabel("—")
            value_label.setObjectName("hudData")
            value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            grid.addWidget(caption_label, index, 0)
            grid.addWidget(value_label, index, 1)
            self._info[key] = (caption_label, value_label)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)

        # Pie
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 2, 0, 0)
        self._mode = QLabel("")
        self._mode.setObjectName("hudFooter")
        self._uec = QLabel("")
        self._uec.setObjectName("hudFooter")
        footer.addWidget(self._mode)
        footer.addStretch(1)
        footer.addWidget(self._uec)
        layout.addLayout(footer)

    # -- Datos ---------------------------------------------------------------
    def refresh(self) -> None:
        if self.mock or self.telemetry is None:
            self._apply_disconnected("MOCK", "sin datos del juego")
            return

        snap = self.telemetry.snapshot()
        if not snap.connected:
            self._apply_disconnected("Sin conexión", snap.error or "puerto 2942")
            return

        self._dot.setStyleSheet("color: #30a46c;")
        v = snap.vehicle
        p = snap.player

        self._name.setText(v.name or "Nave sin identificar")
        subtitle = " · ".join(
            part for part in (v.manufacturer, v.vehicle_type or v.class_name) if part
        )
        self._subtitle.setText(subtitle or "—")

        self._speed.setText(f"{v.speed:,.0f}".replace(",", "."))

        badges = []
        if v.landed:
            badges.append("ATERRIZADA")
        if v.gear:
            badges.append("TREN")
        if v.vtol:
            badges.append("VTOL")
        if v.boost_engaged:
            badges.append("BOOST")
        self._flight_state.setText(" · ".join(badges))

        self._gauges["hydrogen"].set_value(
            _fraction_percent(v.hydrogen_fuel), _percent_text(v.hydrogen_fuel)
        )
        self._gauges["quantum"].set_value(
            _fraction_percent(v.quantum_fuel), _percent_text(v.quantum_fuel)
        )
        self._gauges["shields"].set_value(
            _fraction_percent(v.shields_level), _percent_text(v.shields_level)
        )
        self._gauges["hull"].set_value(
            _ratio_percent(v.health_current, v.health_max),
            _ratio_text(v.health_current, v.health_max),
        )
        self._gauges["boost"].set_value(
            _fraction_percent(v.boost_reserves), _percent_text(v.boost_reserves)
        )
        self._gauges["health"].set_value(
            _ratio_percent(p.health_current, p.health_max),
            _ratio_text(p.health_current, p.health_max),
        )
        self._gauges["oxygen"].set_value(
            _ratio_percent(p.oxygen_current, p.oxygen_max),
            _ratio_text(p.oxygen_current, p.oxygen_max),
        )

        self._set_info("g", _ratio_text(v.g_current, v.g_max, unit="G", digits=1))
        self._set_info("altitude", _fmt(v.altitude, " m"))
        self._set_info("radar_altitude", _fmt(v.radar_altitude, " m"))
        self._set_info("vertical_speed", _fmt(v.vertical_speed, " m/s", digits=1, signed=True))
        self._set_info("heading", _fmt(v.heading, "°"))
        self._set_info(
            "atmospheric_density", _fmt(v.atmospheric_density, "", digits=2)
        )

        mode_parts = []
        if p.locomotion:
            mode_parts.append(p.locomotion)
        if p.crew_role:
            mode_parts.append(p.crew_role)
        if p.seat_name:
            mode_parts.append(p.seat_name)
        self._mode.setText(" · ".join(mode_parts))

        if p.uec_balance is not None:
            self._uec.setText(f"{p.uec_balance:,} aUEC".replace(",", "."))
        else:
            self._uec.setText("")

        self._sync_size()

    def _set_info(self, key: str, text: str | None) -> None:
        caption, value = self._info[key]
        visible = text is not None
        caption.setVisible(visible)
        value.setVisible(visible)
        if text is not None:
            value.setText(text)

    def _apply_disconnected(self, title: str, detail: str) -> None:
        self._dot.setStyleSheet("color: #e5484d;")
        self._name.setText(title)
        self._subtitle.setText(detail)
        self._speed.setText("—")
        self._flight_state.setText("")
        for gauge in self._gauges.values():
            gauge.setVisible(False)
        for caption, value in self._info.values():
            caption.setVisible(False)
            value.setVisible(False)
        self._mode.setText("")
        self._uec.setText("")
        self._sync_size()

    def _sync_size(self) -> None:
        """Ajusta la altura solo cuando cambia qué datos están visibles."""
        widgets = list(self._gauges.values())
        for caption, value in self._info.values():
            widgets.extend((caption, value))
        signature = tuple(widget.isVisibleTo(self) for widget in widgets)
        if signature != getattr(self, "_size_signature", None):
            self._size_signature = signature
            self.adjustSize()

    # -- Arrastre ------------------------------------------------------------
    def mousePressEvent(self, event) -> None:  # noqa: N802 - API Qt
        if event.button() == Qt.LeftButton:
            self._drag_pos = (
                event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            )
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 - API Qt
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - API Qt
        self._drag_pos = None

    def keyPressEvent(self, event) -> None:  # noqa: N802 - API Qt
        if event.key() == Qt.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)


# --- Formato ----------------------------------------------------------------
def _fmt(value: float | None, unit: str = "", digits: int = 0, signed: bool = False) -> str | None:
    if value is None:
        return None
    number = f"{value:+,.{digits}f}" if signed else f"{value:,.{digits}f}"
    return f"{number.replace(',', '.')}{unit}"


def _ratio_text(
    current: float | None,
    maximum: float | None,
    unit: str = "",
    digits: int = 0,
) -> str | None:
    if current is None:
        return None
    if maximum:
        suffix = f" {unit}" if unit else ""
        return f"{current:.{digits}f} / {maximum:.{digits}f}{suffix}"
    suffix = f" {unit}" if unit else ""
    return f"{current:.{digits}f}{suffix}"


def _ratio_percent(current: float | None, maximum: float | None) -> float | None:
    if current is None:
        return None
    if maximum:
        return current / maximum * 100.0
    return None


def _fraction_percent(value: float | None) -> float | None:
    """Normaliza un valor 0..1 (formato habitual de CIG) a porcentaje."""
    if value is None:
        return None
    if 0.0 <= value <= 1.5:
        return value * 100.0
    return value


def _percent_text(value: float | None) -> str:
    if value is None:
        return "—"
    normalized = _fraction_percent(value)
    return "—" if normalized is None else f"{normalized:.0f}%"
