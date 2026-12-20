"""Largest-triangle or interval downsampling for display."""

from app.models.sensor_reading import SensorReading


def downsample(readings: list[SensorReading], limit: int = 5000) -> list[SensorReading]:
    if limit < 2 or len(readings) <= limit:
        return readings
    step = (len(readings) - 1) / (limit - 1)
    indices = [round(index * step) for index in range(limit)]
    indices = sorted(set(indices))
    return [readings[index] for index in indices]