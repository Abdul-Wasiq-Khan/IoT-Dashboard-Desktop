"""Shared application state that does not depend on Qt."""

from dataclasses import dataclass, field


@dataclass
class AppState:
    """Tracks the active source and lightweight connection status."""

    active_device: str | None = None
    active_sensor: str = "temperature"
    live: bool = True
    rejected_readings: int = 0
    connected_sources: set[str] = field(default_factory=set)
