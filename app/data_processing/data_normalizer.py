"""Parse incoming JSON or Python dictionary payloads into canonical SensorReading objects."""

import ast
from datetime import datetime, timezone
import json
from typing import Any
from uuid import uuid4

from pydantic import ValidationError

from app.core.exceptions import ValidationError as InputValidationError
from app.models.sensor_reading import SensorReading


_RESERVED_KEYS = {
    "device_id",
    "device",
    "timestamp",
    "ts",
    "unit",
    "units",
    "sequence",
    "seq",
    "reading_id",
    "id",
    "metadata",
    "readings",
    "source",
}


def parse_payload_text(text: str | bytes | bytearray) -> Any:
    """Safely parse a JSON string or Python dict/list literal string."""
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("utf-8")
    if not isinstance(text, str):
        return text
    stripped = text.strip()
    if not stripped:
        raise InputValidationError("empty payload")
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        try:
            parsed = ast.literal_eval(stripped)
        except (ValueError, SyntaxError) as exc:
            raise InputValidationError("invalid JSON or Python dictionary literal") from exc
        if not isinstance(parsed, (dict, list)):
            raise InputValidationError("payload must be a JSON object, Python dict, or list of dicts")
        return parsed


def _timestamp(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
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


def _flatten_dict(data: dict[str, Any], prefix: str = "") -> list[tuple[str, Any]]:
    """Flatten nested dicts into (dotted_key_name, scalar_value) pairs."""
    pairs: list[tuple[str, Any]] = []
    for key, val in data.items():
        if not prefix and key in _RESERVED_KEYS:
            continue
        full_key = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(val, dict):
            pairs.extend(_flatten_dict(val, full_key))
        elif isinstance(val, (int, float, bool, str)):
            pairs.append((full_key, val))
    return pairs


def normalize_message(
    raw: Any,
    source: str,
    *,
    allow_default_device: bool = False,
    default_device_id: str = "iot-device",
    allow_flat_dict: bool = False,
) -> list[SensorReading]:
    """Normalize a single-reading message, batch envelope, or flat JSON/Python dict.

    Supports:
    - Canonical single: {"device_id": "esp32", "sensor": "temperature", "value": 24.5}
    - Canonical batch:  {"device_id": "esp32", "readings": [{"sensor": "temp", "value": 24.5}]}
    - Flat dict (when allow_flat_dict=True):
        {"device_id": "esp32", "temperature": 24.5, "humidity": 58.0}
      Each key becomes a SensorReading whose `sensor` equals that key name!
    - Lists of dicts (when allow_flat_dict=True):
        [{"temperature": 24.5, "humidity": 58}, {"temperature": 25.1, "humidity": 57}]
    """
    if isinstance(raw, (bytes, bytearray)):
        raw = bytes(raw).decode("utf-8")
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise InputValidationError("invalid JSON") from exc

    if isinstance(raw, list) and allow_flat_dict:
        combined: list[SensorReading] = []
        for idx, item in enumerate(raw):
            if not isinstance(item, dict):
                raise InputValidationError("each item in list must be an object/dict")
            normalized = normalize_message(
                item,
                source,
                allow_default_device=allow_default_device,
                default_device_id=default_device_id,
                allow_flat_dict=True,
            )
            for reading in normalized:
                if reading.sequence is None:
                    reading.sequence = idx
            combined.extend(normalized)
        if not combined:
            raise InputValidationError("no usable readings found in list")
        return combined

    if not isinstance(raw, dict):
        raise InputValidationError("message must be a JSON object")
    if len(json.dumps(raw, default=str, ensure_ascii=False).encode("utf-8")) > 1_000_000:
        raise InputValidationError("message exceeds 1 MB")

    device_id = raw.get("device_id") or raw.get("device")
    if not device_id:
        if allow_default_device:
            device_id = default_device_id
        else:
            raise InputValidationError("device_id or device is required")

    entries = raw.get("readings")
    if entries is not None:
        if not isinstance(entries, list) or not entries:
            raise InputValidationError("readings must be a non-empty array")
        if len(entries) > 1000:
            raise InputValidationError("batch exceeds 1000 readings")
    elif "sensor" in raw and "value" in raw:
        entries = [raw]
    elif allow_flat_dict:
        pairs = _flatten_dict(raw)
        if not pairs:
            raise InputValidationError("no data keys found in dictionary")
        timestamp = raw.get("timestamp", raw.get("ts"))
        units = raw.get("units") if isinstance(raw.get("units"), dict) else {}
        default_unit = raw.get("unit") if isinstance(raw.get("unit"), str) else None
        seq = raw.get("sequence", raw.get("seq"))
        now = datetime.now(timezone.utc)
        readings: list[SensorReading] = []
        try:
            device_timestamp = _timestamp(timestamp)
            for key, value in pairs:
                readings.append(
                    SensorReading(
                        reading_id=str(uuid4()),
                        device_id=str(device_id),
                        sensor=key,
                        value=value,
                        unit=units.get(key, default_unit),
                        device_timestamp=device_timestamp,
                        received_timestamp=now,
                        source=source,
                        sequence=seq if isinstance(seq, int) and not isinstance(seq, bool) else None,
                        metadata={"transport": source, "format": "flat_dict"},
                    )
                )
        except (ValidationError, ValueError, OverflowError, OSError) as exc:
            raise InputValidationError(str(exc)) from exc
        return readings
    else:
        entries = [raw]

    readings = []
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
                sequence=entry.get("sequence", entry.get("seq")),
                metadata={"transport": source},
            )
            readings.append(reading)
        except (ValidationError, ValueError, OverflowError, OSError) as exc:
            raise InputValidationError(str(exc)) from exc
    return readings
