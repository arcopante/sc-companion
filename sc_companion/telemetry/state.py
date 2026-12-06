"""Estado normalizado de la telemetría.

Los campos marcados como ``None`` son *opcionales*: solo se rellenan cuando el
frame trae el campo. Así el HUD puede ocultar los datos no disponibles en la
versión actual del juego.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields


def _declared_kwargs(instance) -> dict:
    """Campos declarados de un dataclass, ignorando atributos dinámicos.

    Así ``copy()`` nunca falla aunque algo haya creado un atributo que no está
    en la definición del snapshot.
    """
    return {item.name: getattr(instance, item.name) for item in fields(instance)}


@dataclass
class PowerSystem:
    """Un sistema de energía de la nave (reactores, motores, escudos…).

    ``enabled`` es el estado on/off cuando el frame lo trae; ``current`` y
    ``maximum`` son la carga cuando el frame la trae como números.
    """

    name: str
    enabled: bool | None = None
    current: float | None = None
    maximum: float | None = None


@dataclass
class VehicleSnapshot:
    # Identidad (confirmado)
    name: str | None = None
    class_name: str | None = None
    manufacturer: str | None = None
    vehicle_type: str | None = None

    # Instrumentos (confirmado)
    speed: float = 0.0            # m/s
    hydrogen_fuel: float = 0.0    # %
    quantum_fuel: float = 0.0     # %
    g_current: float = 0.0
    g_max: float = 0.0

    # Instrumentos ampliados (inferido / experimental)
    boost_engaged: bool | None = None
    boost_output: float | None = None
    boost_reserves: float | None = None
    boost_critical: bool | None = None
    altitude: float | None = None          # m
    radar_altitude: float | None = None    # m
    vertical_speed: float | None = None    # m/s
    atmospheric_density: float | None = None
    heading: float | None = None           # grados 0-360

    # Estado de vuelo (inferido)
    landed: bool | None = None
    gear: bool | None = None
    vtol: bool | None = None

    # Escudos y casco (inferido)
    shields_level: float | None = None     # 0..1 normalmente
    health_current: float | None = None
    health_max: float | None = None

    # Nombres de los grupos de energía presentes (sin valores todavía)
    power_groups: list[str] = field(default_factory=list)

    # Estado y carga de cada sistema de energía
    power_systems: list[PowerSystem] = field(default_factory=list)


@dataclass
class PlayerSnapshot:
    # Vitals (salud confirmada; resto inferido)
    health_current: float = 0.0
    health_max: float = 0.0
    oxygen_current: float | None = None
    oxygen_max: float | None = None
    hunger_current: float | None = None
    hunger_max: float | None = None
    thirst_current: float | None = None
    thirst_max: float | None = None
    body_temperature: float | None = None
    heart_rate: float | None = None

    # Estado (inferido)
    locomotion: str | None = None
    crew_role: str | None = None
    seat_name: str | None = None
    uec_balance: int | None = None


@dataclass
class TelemetrySnapshot:
    connected: bool = False
    error: str | None = None
    frames: int = 0
    last_update: float = 0.0
    vehicle: VehicleSnapshot = field(default_factory=VehicleSnapshot)
    player: PlayerSnapshot = field(default_factory=PlayerSnapshot)

    def copy(self) -> "TelemetrySnapshot":
        return TelemetrySnapshot(
            connected=self.connected,
            error=self.error,
            frames=self.frames,
            last_update=self.last_update,
            vehicle=VehicleSnapshot(**_declared_kwargs(self.vehicle)),
            player=PlayerSnapshot(**_declared_kwargs(self.player)),
        )
