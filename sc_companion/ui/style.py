"""Hoja de estilos de la barra de botones."""

STYLE = """
#panel {
    background-color: rgba(18, 20, 26, 238);
    border: 1px solid rgba(120, 140, 180, 90);
    border-radius: 10px;
}
QLabel#dot {
    font-size: 14px;
    color: #666c7a;
}
QLabel#status {
    color: #cfd6e4;
    font-size: 11px;
    padding-right: 6px;
}
QLabel#group {
    color: #7f8aa3;
    font-size: 9px;
    letter-spacing: 1px;
}
QPushButton#action {
    background-color: rgba(40, 46, 60, 255);
    color: #e6ebf5;
    border: 1px solid rgba(120, 140, 180, 70);
    border-radius: 8px;
    padding: 4px 8px;
    font-size: 10px;
}
QPushButton#action:hover {
    background-color: rgba(56, 66, 88, 255);
    border-color: rgba(140, 170, 220, 150);
}
QPushButton#action:pressed {
    background-color: rgba(30, 120, 200, 255);
    border-color: rgba(120, 190, 255, 200);
}
QPushButton#action:disabled {
    color: #5b6272;
    background-color: rgba(30, 34, 44, 255);
}
QPushButton#quit {
    background: transparent;
    color: #8a93a6;
    border: none;
    font-size: 13px;
}
QPushButton#quit:hover {
    color: #ff6b6b;
}
QFrame#sep {
    background-color: rgba(120, 140, 180, 60);
    border: none;
}
"""

HUD_STYLE = """
QFrame#hudPanel {
    background-color: rgba(14, 16, 22, 225);
    border: 1px solid rgba(120, 140, 180, 90);
    border-radius: 12px;
}
QLabel#hudDot {
    font-size: 12px;
    color: #666c7a;
}
QLabel#hudName {
    color: #eef2fa;
    font-size: 15px;
    font-weight: 600;
}
QLabel#hudSubtitle {
    color: #7f8aa3;
    font-size: 10px;
}
QLabel#hudSpeed {
    color: #f5f8ff;
    font-size: 34px;
    font-weight: 300;
}
QLabel#hudUnit {
    color: #7f8aa3;
    font-size: 11px;
    padding-bottom: 7px;
}
QLabel#hudBadge {
    color: #38bdf8;
    font-size: 9px;
    letter-spacing: 1px;
}
QLabel#hudCaption {
    color: #7f8aa3;
    font-size: 10px;
    letter-spacing: 1px;
}
QLabel#hudValue {
    color: #cfd6e4;
    font-size: 10px;
}
QLabel#hudData {
    color: #e6ebf5;
    font-size: 11px;
}
QLabel#hudFooter {
    color: #6f7a90;
    font-size: 9px;
}
QPushButton#hudQuit {
    background: transparent;
    color: #8a93a6;
    border: none;
    font-size: 12px;
}
QPushButton#hudQuit:hover {
    color: #ff6b6b;
}
QProgressBar#hudBar {
    background-color: rgba(60, 68, 86, 140);
    border: none;
    border-radius: 4px;
}
QPlainTextEdit#logView {
    background-color: rgba(8, 10, 14, 200);
    color: #cfd6e4;
    border: 1px solid rgba(120, 140, 180, 60);
    border-radius: 6px;
    padding: 6px;
    font-family: monospace;
    font-size: 10px;
}
"""
