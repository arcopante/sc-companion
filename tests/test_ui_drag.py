"""Pruebas del arrastre de las ventanas frameless (barra de botones y HUD)."""

from __future__ import annotations

import os
import unittest

# Debe fijarse antes de crear la QApplication: las pruebas no necesitan pantalla.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication, QPushButton, QWidget

    from sc_companion.telemetry.actions import MockActionClient
    from sc_companion.ui.button_bar import ButtonBar
    from sc_companion.ui.hud import HudPanel

    QT_AVAILABLE = True
except ImportError:  # pragma: no cover - entorno sin PySide6/grpc
    QT_AVAILABLE = False


class _ManualHud(HudPanel):
    """HUD sin ``startSystemMove``: obliga al arrastre manual."""

    def _start_system_move(self) -> bool:
        return False


class _SystemMoveHud(HudPanel):
    """HUD que simula un compositor que sí acepta ``startSystemMove``."""

    calls = 0

    def _start_system_move(self) -> bool:
        type(self).calls += 1
        return True


class _ManualBar(ButtonBar):
    def _start_system_move(self) -> bool:
        return False


class _SystemMoveBar(ButtonBar):
    calls = 0

    def _start_system_move(self) -> bool:
        type(self).calls += 1
        return True


def _send(widget: QWidget, etype, local: QPointF, glob: QPointF, button, buttons) -> None:
    event = QMouseEvent(etype, local, glob, button, buttons, Qt.NoModifier)
    QApplication.sendEvent(widget, event)


def _press(widget: QWidget) -> None:
    local = QPointF(widget.rect().center())
    glob = QPointF(widget.mapToGlobal(widget.rect().center()))
    _send(widget, QEvent.MouseButtonPress, local, glob, Qt.LeftButton, Qt.LeftButton)


def _release(widget: QWidget) -> None:
    local = QPointF(widget.rect().center())
    glob = QPointF(widget.mapToGlobal(widget.rect().center()))
    _send(widget, QEvent.MouseButtonRelease, local, glob, Qt.LeftButton, Qt.NoButton)


@unittest.skipUnless(QT_AVAILABLE, "PySide6 no disponible")
class DragTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    # -- Utilidades ----------------------------------------------------------
    def _show(self, window: QWidget) -> QWidget:
        self.addCleanup(window.deleteLater)
        window.show()
        self.app.processEvents()
        window.move(200, 200)
        self.app.processEvents()
        return window

    def _drag(self, window: QWidget, child: QWidget, dx: int, dy: int) -> None:
        """Arrastra desde ``child`` y comprueba que ``window`` se mueve (dx, dy)."""
        start = window.pos()

        local = QPointF(5, 5)
        glob = QPointF(child.mapToGlobal(child.rect().topLeft())) + local
        _send(child, QEvent.MouseButtonPress, local, glob, Qt.LeftButton, Qt.LeftButton)

        target = glob + QPointF(dx, dy)
        _send(
            child,
            QEvent.MouseMove,
            local + QPointF(dx, dy),
            target,
            Qt.NoButton,
            Qt.LeftButton,
        )
        self.app.processEvents()

        self.assertEqual(
            (window.pos().x(), window.pos().y()),
            (start.x() + dx, start.y() + dy),
            "la ventana no se movió con el arrastre",
        )

        _send(
            child,
            QEvent.MouseButtonRelease,
            local,
            target,
            Qt.LeftButton,
            Qt.NoButton,
        )
        self.assertIsNone(window._drag_pos, "_drag_pos no se reinició al soltar")

    def _assert_delegated(self, window: QWidget, child: QWidget, counter: type) -> None:
        """Con ``startSystemMove`` disponible, el movimiento lo hace el compositor."""
        counter.calls = 0
        start = window.pos()

        local = QPointF(5, 5)
        glob = QPointF(child.mapToGlobal(child.rect().topLeft())) + local
        _send(child, QEvent.MouseButtonPress, local, glob, Qt.LeftButton, Qt.LeftButton)
        self.assertEqual(counter.calls, 1, "no se pidió startSystemMove al compositor")
        self.assertIsNone(window._drag_pos, "se inició un arrastre manual además")

        _send(
            child,
            QEvent.MouseMove,
            local + QPointF(40, 40),
            glob + QPointF(40, 40),
            Qt.NoButton,
            Qt.LeftButton,
        )
        self.app.processEvents()
        self.assertEqual(
            (window.pos().x(), window.pos().y()),
            (start.x(), start.y()),
            "la ventana se movió por su cuenta en vez de delegar",
        )

    # -- HUD -----------------------------------------------------------------
    def test_hud_drags_from_child_label(self) -> None:
        hud = self._show(_ManualHud(None, mock=True))
        self._drag(hud, hud._name, 60, 35)

    def test_hud_drags_from_gauge_bar(self) -> None:
        hud = self._show(_ManualHud(None, mock=True))
        self._drag(hud, hud._gauges["hydrogen"], -40, 20)

    def test_hud_delegates_to_system_move(self) -> None:
        hud = self._show(_SystemMoveHud(None, mock=True))
        self._assert_delegated(hud, hud._name, _SystemMoveHud)

    def test_hud_close_button_does_not_drag(self) -> None:
        hud = self._show(_ManualHud(None, mock=True))
        close_button = hud.findChild(QPushButton)
        self.assertIsNotNone(close_button)
        _press(close_button)
        self.assertIsNone(hud._drag_pos, "el botón de cerrar inició un arrastre")
        _release(close_button)
        self.app.processEvents()
        self.assertFalse(hud.isVisible(), "el botón de cerrar no ocultó el HUD")

    # -- Barra ---------------------------------------------------------------
    def _bar(self, cls=_ManualBar) -> tuple[ButtonBar, MockActionClient]:
        actions = MockActionClient()
        bar = self._show(cls(None, actions, mock=True))
        return bar, actions

    def test_bar_drags_from_status_label(self) -> None:
        bar, _ = self._bar()
        self._drag(bar, bar._status, 80, -25)

    def test_bar_drags_from_group_title(self) -> None:
        bar, _ = self._bar()
        title = bar.findChild(QWidget, "group") or bar._dot
        self._drag(bar, title, 15, 45)

    def test_bar_delegates_to_system_move(self) -> None:
        bar, _ = self._bar(_SystemMoveBar)
        self._assert_delegated(bar, bar._status, _SystemMoveBar)

    def test_bar_action_buttons_still_click(self) -> None:
        bar, actions = self._bar()
        button = next(
            widget
            for widget in bar.findChildren(QPushButton)
            if widget.objectName() == "action" and widget.isEnabled()
        )
        _press(button)
        self.assertIsNone(bar._drag_pos, "un botón de acción inició un arrastre")
        _release(button)
        self.app.processEvents()
        self.assertEqual(len(actions.triggered), 1, "el clic no llegó a la acción")

    def test_bar_quit_button_closes(self) -> None:
        bar, _ = self._bar()
        _press(bar.findChild(QPushButton, "quit"))
        _release(bar.findChild(QPushButton, "quit"))
        self.app.processEvents()
        self.assertFalse(bar.isVisible(), "el botón de cerrar no cerró la barra")


if __name__ == "__main__":
    unittest.main()
