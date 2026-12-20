"""CSV export for canonical sensor readings."""

import csv
from pathlib import Path

from app.models.sensor_reading import SensorReading


def export_readings_csv(path: Path, readings: list[SensorReading]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["reading_id", "device_id", "sensor", "value", "unit", "timestamp", "source", "sequence"]
        )
        for reading in readings:
            writer.writerow(
                [
                    reading.reading_id,
                    reading.device_id,
                    reading.sensor,
                    reading.value,
                    reading.unit or "",
                    (reading.device_timestamp or reading.received_timestamp).isoformat(),
                    reading.source,
                    reading.sequence or "",
                ]
            )
    return len(readings)