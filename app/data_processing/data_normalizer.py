"""Parse incoming JSON-compatible data into canonical SensorReading objects."""

from datetime import datetime, timezone
import json
from typing import Any
from uuid import uuid4

from pydantic import ValidationError

from app.core.exceptions import ValidationError as InputValidationError
from app.models.sensor_reading import SensorReading


def _timestamp(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if abs(number) > 100_000_000_000:
            number /= 1000
        return datetime.fromtimestamp(number, tz=timezone.utc)
    if isinstance(value, str):
        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    raise InputValidationError("timestamp must be ISO-8601, Unix seconds, or Unix milliseconds")


def normalize_message(raw: Any, source: str) -> list[SensorReading]:
    """Normalize a single-reading message or batch envelope."""
    if isinstance(raw, (bytes, bytearray)):
        raw = bytes(raw).decode("utf-8")
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise InputValidationError("invalid JSON") from exc
    if not isinstance(raw, dict):
        raise InputValidationError("message must be a JSON object")
    if len(json.dumps(raw, ensure_ascii=False).encode("utf-8")) > 1_000_000:
        raise InputValidationError("message exceeds 1 MB")

    device_id = raw.get("device_id") or raw.get("device")
    if not device_id:
        raise InputValidationError("device_id or device is required")

    entries = raw.get("readings")
    if entries is not None:
        if not isinstance(entries, list) or not entries:
            raise InputValidationError("readings must be a non-empty array")
        if len(entries) > 1000:
            raise InputValidationError("batch exceeds 1000 readings")
    else:
        entries = [raw]

    readings: list[SensorReading] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise InputValidationError("each reading must be a JSON object")
        sensor = entry.get("sensor")
        if not sensor:
            raise InputValidationError("sensor is required")
        if "value" not in entry:
            raise InputValidationError("value is required")
        timestamp = entry.get("timestamp", entry.get("ts", raw.get("timestamp", raw.get("ts"))))
        try:
            device_timestamp = _timestamp(timestamp)
            reading = SensorReading(
                reading_id=str(entry.get("reading_id") or entry.get("id") or uuid4()),
                device_id=str(entry.get("device_id") or entry.get("device") or device_id),
                sensor=str(sensor),
                value=entry["value"],
                unit=entry.get("unit"),
                device_timestamp=device_timestamp,
                received_timestamp=datetime.now(timezone.utc),
                source=source,
                sequence=entry.get("sequence"),
                metadata={"transport": source},
            )
            readings.append(reading)
        except (ValidationError, ValueError, OverflowError, OSError) as exc:
            raise InputValidationError(str(exc)) from exc
    return readings