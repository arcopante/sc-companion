"""Pruebas del ciclo de vida: cerrar la barra termina la aplicación."""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QTimer

    from sc_companion.telemetry.actions import MockActionClient
    from sc_companion.ui.button_bar import ButtonBar
    from sc_companion.ui.hud import HudPanel

    QT_AVAILABLE = True
except ImportError:  # pragma: no cover - entorno sin PySide6/grpc
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PySide6 no disponible")
class CloseTests(unittest.TestCase):
    def setUp(self) -> None:
        from PySide6.QtWidgets import QApplication

        self.app = QApplication.instance() or QApplication([])

    def _run_until_quit(self, action) -> list[str]:
        """Ejecuta el bucle hasta que la app termine (con red de seguridad)."""
        seen: list[str] = []
        slot = lambda: seen.append("aboutToQuit")  # noqa: E731 - ranura simple
        self.app.aboutToQuit.connect(slot)
        self.addCleanup(lambda: self.app.aboutToQuit.disconnect(slot))

        # Si el cierre no termina la app, la cortamos a los 2 s para no colgar.
        safety = QTimer()
        safety.setSingleShot(True)
        safety.timeout.connect(self.app.quit)
        safety.start(2000)
        self.addCleanup(safety.stop)

        QTimer.singleShot(0, action)
        self.app.exec()
        return seen

    def test_closing_bar_quits_app_with_hud_visible(self) -> None:
        bar = ButtonBar(None, MockActionClient(), mock=True)
        hud = HudPanel(None, mock=True)
        self.addCleanup(bar.deleteLater)
        self.addCleanup(hud.deleteLater)
        bar.show()
        hud.show()
        self.app.processEvents()

        seen = self._run_until_quit(bar.close)
        self.assertIn("aboutToQuit", seen, "cerrar la barra no terminó la aplicación")

    def test_hiding_hud_keeps_app_alive(self) -> None:
        """El ✕ del HUD solo lo oculta: la barra sigue viva."""
        bar = ButtonBar(None, MockActionClient(), mock=True)
        hud = HudPanel(None, mock=True)
        self.addCleanup(bar.deleteLater)
        self.addCleanup(hud.deleteLater)
        bar.show()
        hud.show()
        self.app.processEvents()

        seen = self._run_until_quit(lambda: (hud.hide(), bar.close()))
        self.assertFalse(hud.isVisible())
        self.assertIn("aboutToQuit", seen)


if __name__ == "__main__":
    unittest.main()
