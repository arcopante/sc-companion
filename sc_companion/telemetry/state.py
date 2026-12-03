"""Estado normalizado de la telemetría."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class VehicleSnapshot:
    name: str | None = None
    class_name: str | None = None
    speed: float = 0.0            # m/s
    hydrogen_fuel: float = 0.0    # %
    quantum_fuel: float = 0.0     # %
    g_current: float = 0.0
    g_max: float = 0.0


@dataclass
class PlayerSnapshot:
    health_current: float = 0.0
    health_max: float = 0.0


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
            vehicle=VehicleSnapshot(**vars(self.vehicle)),
            player=PlayerSnapshot(**vars(self.player)),
        )
