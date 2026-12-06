"""Arrastre de ventanas frameless (barra de botones y HUD).

Dos problemas que este mixin resuelve:

1. Los widgets hijos (paneles, etiquetas, barras de progreso…) consumen los
   eventos de ratón, así que los ``mousePressEvent`` / ``mouseMoveEvent`` de la
   ventana solo se disparan en las zonas sin hijos. Por eso se instala un filtro
   de eventos en todo el árbol de widgets, dejando fuera los botones para que
   sigan respondiendo a sus clics.

2. En Wayland un cliente no puede posicionar su propia ventana: ``QWidget.move()``
   lo ignora el compositor. Por eso el arrastre se delega en
   ``QWindow.startSystemMove()`` (lo soporta KWin/GNOME en Wayland y cualquier WM
   en X11) y solo se cae al arrastre manual si la plataforma no lo ofrece.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtWidgets import QPushButton, QWidget

log = logging.getLogger(__name__)


class DraggableWindow:
    """Mixin de arrastre. Úsalo como ``class MiVentana(DraggableWindow, QWidget)``.

    Tras construir la interfaz, llama a :meth:`install_drag_targets` con el panel
    raíz para que el arrastre también funcione sobre sus widgets hijos.
    """

    _drag_pos: QPoint | None = None

    # -- Instalación ---------------------------------------------------------
    def install_drag_targets(self, root: QWidget) -> None:
        """Instala el filtro de arrastre en ``root`` y en todos sus descendientes.

        Los ``QPushButton`` quedan fuera: deben seguir recibiendo sus clics sin
        iniciar un arrastre.
        """
        for widget in (root, *root.findChildren(QWidget)):
            if isinstance(widget, QPushButton):
                continue
            widget.installEventFilter(self)

    # -- Eventos -------------------------------------------------------------
    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - API Qt
        etype = event.type()
        if etype == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            self._drag_begin(event)
        elif etype == QEvent.MouseMove and event.buttons() & Qt.LeftButton:
            self._drag_update(event)
        elif etype == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton:
            self._drag_end()
        else:
            return False
        # El filtro está instalado en todo el árbol y Qt propaga el mismo evento a
        # los ancestros mientras el receptor no lo gestione. Devolver True lo
        # consume aquí: una sola gestión por pulsación (y un solo startSystemMove).
        # Los widgets filtrados (etiquetas, paneles, barras) no usan el ratón, y
        # los botones quedan fuera del filtro, así que sus clics no se ven afectados.
        event.accept()
        return True

    def mousePressEvent(self, event) -> None:  # noqa: N802 - API Qt
        self._drag_begin(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 - API Qt
        self._drag_update(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - API Qt
        self._drag_end()
        super().mouseReleaseEvent(event)

    # -- Lógica --------------------------------------------------------------
    def _drag_begin(self, event) -> None:
        if event.button() != Qt.LeftButton:
            return
        self._drag_pos = None
        if self._start_system_move():
            # El compositor se encarga: deja de llegarnos el resto de la secuencia.
            return
        # Fallback manual (X11, offscreen, plataformas sin startSystemMove).
        self._drag_pos = (
            event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        )

    def _drag_update(self, event) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def _drag_end(self) -> None:
        self._drag_pos = None

    def _start_system_move(self) -> bool:
        """Pide al gestor de ventanas / compositor que mueva la ventana."""
        handle = self.windowHandle()
        if handle is None:
            return False
        started = bool(handle.startSystemMove())
        log.debug("arrastre: startSystemMove() -> %s", started)
        return started
