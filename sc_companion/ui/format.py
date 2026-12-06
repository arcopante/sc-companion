"""Formato de valores para la interfaz.

Lo comparten el HUD y las ventanas auxiliares (energía, componentes) para que
los números se muestren igual en todas partes.
"""

from __future__ import annotations


def fmt(
    value: float | None, unit: str = "", digits: int = 0, signed: bool = False
) -> str | None:
    """Formatea un número con separador de miles europeo y su unidad."""
    if value is None:
        return None
    number = f"{value:+,.{digits}f}" if signed else f"{value:,.{digits}f}"
    return f"{number.replace(',', '.')}{unit}"


def ratio_text(
    current: float | None,
    maximum: float | None,
    unit: str = "",
    digits: int = 0,
) -> str | None:
    """``actual / máximo`` con unidad, o solo el actual si no hay máximo."""
    if current is None:
        return None
    if maximum:
        suffix = f" {unit}" if unit else ""
        return f"{current:.{digits}f} / {maximum:.{digits}f}{suffix}"
    suffix = f" {unit}" if unit else ""
    return f"{current:.{digits}f}{suffix}"


def percent_text(value: float | None) -> str:
    """Porcentaje con un decimal entero, o el guion de "sin datos"."""
    if value is None:
        return "—"
    normalized = fraction_percent(value)
    return "—" if normalized is None else f"{normalized:.0f}%"


def fraction_percent(value: float | None) -> float | None:
    """Normaliza un valor 0..1 (formato habitual de CIG) a porcentaje."""
    if value is None:
        return None
    if 0.0 <= value <= 1.5:
        return value * 100.0
    return value


def ratio_percent(current: float | None, maximum: float | None) -> float | None:
    """Porcentaje de ``current`` sobre ``maximum``."""
    if current is None:
        return None
    if maximum:
        return current / maximum * 100.0
    return None


def switch_text(state: bool | None, on: str, off: str, unknown: str = "?") -> str:
    """Texto de un conmutador: encendido, apagado o desconocido."""
    if state is None:
        return unknown
    return on if state else off
