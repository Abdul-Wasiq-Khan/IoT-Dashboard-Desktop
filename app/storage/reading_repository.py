"""Repository helpers for canonical sensor readings."""

from app.models.sensor_reading import SensorReading
from app.storage.local_database import LocalDatabase


class ReadingRepository:
    """Small injected-service wrapper over SQLite reading storage."""

    def __init__(self, database: LocalDatabase) -> None:
        self.database = database

    def insert(self, readings: list[SensorReading]) -> int:
        return self.database.insert_readings(readings)

    def query(
        self,
        device_id: str,
        sensor: str,
        start_iso: str | None = None,
        end_iso: str | None = None,
        limit: int = 50_000,
    ) -> list[SensorReading]:
        return self.database.query_readings(device_id, sensor, start_iso, end_iso, limit)