"""Configurable local sensor simulator for testing dashboards and chart keys."""

from datetime import datetime, timedelta, timezone
import math
import random
from threading import Event, Thread
from typing import Callable
from uuid import uuid4

from app.models.sensor_reading import SensorReading


SCENARIOS = {
    "Lab Sensors": [
        ("temperature", "C"),
        ("humidity", "%"),
        ("pressure", "hPa"),
        ("voltage", "V"),
        ("light", "lux"),
    ],
    "Motor & Power": [
        ("rpm", "rpm"),
        ("current", "A"),
        ("voltage", "V"),
        ("vibration", "g"),
        ("temperature", "C"),
    ],
    "Spike Test": [
        ("temperature", "C"),
        ("humidity", "%"),
        ("co2", "ppm"),
        ("pressure", "hPa"),
    ],
}


def generate_tick_readings(
    tick: int,
    scenario: str = "Lab Sensors",
    device_id: str = "simulator-01",
    timestamp: datetime | None = None,
) -> list[SensorReading]:
    """Generate one multi-key batch of synthetic SensorReading objects."""
    now = timestamp or datetime.now(timezone.utc)
    if scenario == "Motor & Power":
        values = [
            ("rpm", round(1800 + 350 * math.sin(tick / 6.0) + random.uniform(-25, 25), 1), "rpm"),
            ("current", round(2.4 + 0.65 * math.sin(tick / 6.0 + 0.5) + random.uniform(-0.08, 0.08), 2), "A"),
            ("voltage", round(24.0 + 0.4 * math.cos(tick / 9.0) + random.uniform(-0.05, 0.05), 2), "V"),
            ("vibration", round(max(0.05, 0.35 + 0.18 * abs(math.sin(tick / 3.0)) + random.uniform(-0.04, 0.06)), 3), "g"),
            ("temperature", round(42.0 + 6.5 * math.sin(tick / 11.0) + random.uniform(-0.4, 0.4), 2), "C"),
        ]
    elif scenario == "Spike Test":
        spike = random.random() < 0.18
        values = [
            ("temperature", round(24.0 + (random.uniform(10.0, 18.0) if spike else random.uniform(-1.0, 1.2)), 2), "C"),
            ("humidity", round(52.0 + 4.0 * math.sin(tick / 7.0) + (random.uniform(-18, -8) if spike else random.uniform(-1, 1)), 2), "%"),
            ("co2", round(430 + 35 * math.sin(tick / 8.0) + (random.uniform(220, 480) if spike else random.uniform(-12, 12)), 1), "ppm"),
            ("pressure", round(1013.0 + 1.5 * math.cos(tick / 10.0) + random.uniform(-0.3, 0.3), 2), "hPa"),
        ]
    else:  # Default: Lab Sensors
        values = [
            ("temperature", round(24.0 + 3.5 * math.sin(tick / 8.0) + random.uniform(-0.2, 0.2), 2), "C"),
            ("humidity", round(55.0 + 5.0 * math.cos(tick / 10.0) + random.uniform(-0.35, 0.35), 2), "%"),
            ("pressure", round(1013.2 + 2.2 * math.sin(tick / 15.0) + random.uniform(-0.15, 0.15), 2), "hPa"),
            ("voltage", round(3.88 + 0.12 * math.sin(tick / 6.0) + random.uniform(-0.015, 0.015), 3), "V"),
            ("light", round(max(10.0, 420 + 180 * math.sin(tick / 9.0) + random.uniform(-15, 15)), 1), "lux"),
        ]

    return [
        SensorReading(
            reading_id=str(uuid4()),
            device_id=device_id.strip() or "simulator-01",
            sensor=sensor,
            value=value,
            unit=unit,
            received_timestamp=now,
            source="simulation",
            sequence=tick,
            metadata={"transport": "simulation", "scenario": scenario},
        )
        for sensor, value, unit in values
    ]


def generate_burst(
    count: int = 25,
    scenario: str = "Lab Sensors",
    device_id: str = "simulator-01",
    step_seconds: float = 2.0,
) -> list[SensorReading]:
    """Generate a historical burst of readings spaced evenly up to now."""
    now = datetime.now(timezone.utc)
    batch: list[SensorReading] = []
    for i in range(max(1, count)):
        ts = now - timedelta(seconds=(count - i) * step_seconds)
        batch.extend(generate_tick_readings(i + 1, scenario=scenario, device_id=device_id, timestamp=ts))
    return batch


class SimulationReceiver:
    """Publishes synthetic multi-key sensor readings on a background thread."""

    def __init__(
        self,
        callback: Callable[[list[SensorReading]], None],
        status_callback: Callable[[str], None] | None = None,
    ) -> None:
        self.callback = callback
        self.status_callback = status_callback
        self._stop = Event()
        self._thread: Thread | None = None
        self.running: bool = False
        self.scenario: str = "Lab Sensors"
        self.device_id: str = "simulator-01"
        self.tick: int = 0

    def _emit_status(self, message: str) -> None:
        if self.status_callback is not None:
            self.status_callback(message)

    def start(
        self,
        interval_seconds: float = 1.0,
        scenario: str = "Lab Sensors",
        device_id: str = "simulator-01",
    ) -> None:
        if self._thread and self._thread.is_alive():
            self.stop()
        self.scenario = scenario if scenario in SCENARIOS else "Lab Sensors"
        self.device_id = device_id.strip() or "simulator-01"
        self._stop.clear()
        self.running = True
        interval = max(0.1, float(interval_seconds))
        self._thread = Thread(target=self._run, args=(interval,), daemon=True)
        self._thread.start()
        self._emit_status(f"Simulation started ({self.scenario}, every {interval:g}s)")

    def _run(self, interval: float) -> None:
        try:
            # Emit an immediate first tick so users see data right away
            while not self._stop.is_set():
                self.tick += 1
                readings = generate_tick_readings(
                    self.tick,
                    scenario=self.scenario,
                    device_id=self.device_id,
                )
                self.callback(readings)
                if self._stop.wait(interval):
                    break
        finally:
            self.running = False
            self._emit_status("Simulation stopped")

    def stop(self) -> None:
        self._stop.set()
        self.running = False
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
