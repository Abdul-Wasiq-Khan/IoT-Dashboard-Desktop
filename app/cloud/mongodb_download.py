"""MongoDB reading download helpers."""

from datetime import datetime
from typing import Any

from pymongo.database import Database

from app.models.sensor_reading import SensorReading


def download_readings(database: Database[Any], limit: int = 50_000) -> list[SensorReading]:
    rows = list(database["sensor_readings"].find({}, {"_id": 0}).limit(limit))
    return [SensorReading.model_validate(row) for row in rows]