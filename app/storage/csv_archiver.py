"""CSV archiving helpers for local readings."""

from pathlib import Path
from typing import Iterable

from app.models.sensor_reading import SensorReading
from app.storage.csv_exporter import export_readings_csv


def archive_readings(path: Path, readings: Iterable[SensorReading]) -> int:
    """Export readings to an archive and verify the archive was created."""
    values = list(readings)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = export_readings_csv(path, values)
    if not path.is_file() or path.stat().st_size == 0:
        raise IOError("archive verification failed")
    return count
