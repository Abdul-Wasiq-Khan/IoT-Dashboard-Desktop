"""Canonical sensor-reading domain model."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SensorReading(BaseModel):
    """A validated reading from any acquisition source."""

    model_config = ConfigDict(extra="forbid")

    reading_id: str = Field(default_factory=lambda: str(uuid4()))
    device_id: str
    sensor: str
    value: float | int | bool | str
    unit: str | None = None
    device_timestamp: datetime | None = None
    received_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str
    sequence: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("device_id", "sensor", "source")
    @classmethod
    def required_text(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("must be a non-empty string")
        return value.strip()

    @field_validator("device_timestamp", "received_timestamp")
    @classmethod
    def normalize_datetime(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return value
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)