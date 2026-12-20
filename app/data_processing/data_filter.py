"""Timestamp filtering helpers."""

from datetime import datetime
from app.models.sensor_reading import SensorReading


def filter_readings(readings: list[SensorReading], start: datetime | None = None, end: datetime | None = None) -> list[SensorReading]:
    return [
        reading
        for reading in readings
        if (start is None or reading.received_timestamp >= start)
        and (end is None or reading.received_timestamp <= end)
    ]