"""Local sensor simulator."""

import math
import random
from datetime import datetime, timezone
from threading import Event, Thread
from typing import Callable
from uuid import uuid4

from app.models.sensor_reading import SensorReading


class SimulationReceiver:
    """Publishes synthetic temperature and humidity readings."""

    def __init__(self, callback: Callable[[list[SensorReading]], None]) -> None:
        self.callback = callback
        self._stop = Event()
        self._thread: Thread | None = None

    def start(self, interval_seconds: float = 1.0) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = Thread(target=self._run, args=(interval_seconds,), daemon=True)
        self._thread.start()

    def _run(self, interval: float) -> None:
        tick = 0
        while not self._stop.wait(interval):
            tick += 1
            now = datetime.now(timezone.utc)
            readings = [
                SensorReading(
                    reading_id=str(uuid4()),
                    device_id="simulator-01",
                    sensor="temperature",
                    value=round(24 + 3 * math.sin(tick / 8) + random.uniform(-0.15, 0.15), 2),
                    unit="C",
                    received_timestamp=now,
                    source="simulation",
                    sequence=tick,
                ),
                SensorReading(
                    reading_id=str(uuid4()),
                    device_id="simulator-01",
                    sensor="humidity",
                    value=round(55 + 4 * math.sin(tick / 12) + random.uniform(-0.25, 0.25), 2),
                    unit="%",
                    received_timestamp=now,
                    source="simulation",
                    sequence=tick,
                ),
            ]
            self.callback(readings)

    def stop(self) -> None:
        self._stop.set()