"""Thread-safe bounded data buffer."""

from collections import deque
from threading import RLock

from app.models.sensor_reading import SensorReading


class DataBuffer:
    def __init__(self, maxlen: int = 100_000) -> None:
        self._items: deque[SensorReading] = deque(maxlen=maxlen)
        self._lock = RLock()

    def append(self, readings: list[SensorReading]) -> None:
        with self._lock:
            self._items.extend(readings)

    def snapshot(self) -> list[SensorReading]:
        with self._lock:
            return list(self._items)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()