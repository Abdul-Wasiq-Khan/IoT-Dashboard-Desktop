"""Local-first MongoDB sync orchestration."""

from typing import Iterable

from app.cloud.mongodb_sync import upsert_readings
from app.models.sensor_reading import SensorReading
from app.storage.local_database import LocalDatabase


class SyncManager:
    def __init__(self, database: LocalDatabase) -> None:
        self.database = database

    def pending_readings(self, limit: int = 500) -> list[SensorReading]:
        rows = self.database.connection.execute(
            "SELECT r.* FROM outbox o JOIN sensor_readings r ON r.reading_id = o.reading_id "
            "ORDER BY r.received_timestamp ASC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            SensorReading(
                reading_id=row["reading_id"],
                device_id=row["device_id"],
                sensor=row["sensor"],
                value=float(row["value_text"]) if row["value_numeric"] is not None else row["value_text"],
                unit=row["unit"],
                device_timestamp=row["device_timestamp"],
                received_timestamp=row["received_timestamp"],
                source=row["source"],
                sequence=row["sequence"],
                metadata=__import__("json").loads(row["metadata_json"]),
            )
            for row in rows
        ]

    def mark_synced(self, readings: Iterable[SensorReading]) -> None:
        ids = [reading.reading_id for reading in readings]
        if not ids:
            return
        placeholders = ",".join("?" for _ in ids)
        with self.database.connection:
            self.database.connection.execute(
                f"DELETE FROM outbox WHERE reading_id IN ({placeholders})",
                ids,
            )