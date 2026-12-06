"""Registro de mensajes de la barra y ventana que lo muestra."""

from __future__ import annotations

from collections import deque
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .drag import DraggableWindow
from .style import HUD_STYLE

MAX_MESSAGES = 500


class MessageLog:
    """Historial acotado de mensajes con su hora."""

    def __init__(self, limit: int = MAX_MESSAGES):
        self._entries: deque[tuple[datetime, str]] = deque(maxlen=limit)

    def add(self, text: str) -> None:
        self._entries.append((datetime.now(), text))

    def entries(self) -> list[tuple[datetime, str]]:
        return list(self._entries)


class MessagePanel(DraggableWindow, QWidget):
    """Ventana con el registro de mensajes (estado, acciones, avisos)."""

    def __init__(self, log: MessageLog):
        super().__init__()
        self._log = log
        self._last_text = ""

        self.setWindowTitle("sc-companion · Mensajes")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedWidth(420)

        self._build()
        self.setStyleSheet(HUD_STYLE)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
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

        header = QHBoxLayout()
        header.setSpacing(8)

        titles = QVBoxLayout()
        titles.setSpacing(0)
        title = QLabel("Mensajes")
        title.setObjectName("hudName")
        subtitle = QLabel("registro de actividad")
        subtitle.setObjectName("hudSubtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles, 1)

        close_button = QPushButton("✕")
        close_button.setObjectName("hudQuit")
        close_button.setFixedSize(22, 22)
        close_button.setToolTip("Ocultar esta ventana")
        close_button.clicked.connect(self.hide)
        header.addWidget(close_button, 0, Qt.AlignTop)
        layout.addLayout(header)

        # El filtro de arrastre se instala antes de añadir el registro: así el
        # área de texto conserva la selección y la rueda del ratón.
        self.install_drag_targets(panel)

        self._view = QPlainTextEdit()
        self._view.setObjectName("logView")
        self._view.setReadOnly(True)
        self._view.setMinimumHeight(220)
        self._view.setLineWrapMode(QPlainTextEdit.NoWrap)
        layout.addWidget(self._view)

    # -- Visibilidad ---------------------------------------------------------
    def showEvent(self, event) -> None:  # noqa: N802 - API Qt
        super().showEvent(event)
        self._timer.start(400)
        self.refresh()

    def hideEvent(self, event) -> None:  # noqa: N802 - API Qt
        super().hideEvent(event)
        self._timer.stop()

    # -- Datos ---------------------------------------------------------------
    def refresh(self) -> None:
        text = "\n".join(
            f"{moment:%H:%M:%S}  {message}" for moment, message in self._log.entries()
        )
        if text == self._last_text:
            return
        self._last_text = text
        self._view.setPlainText(text)
        self._view.verticalScrollBar().setValue(
            self._view.verticalScrollBar().maximum()
        )
