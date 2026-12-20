"""Serializable dashboard models."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class WidgetModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    widget_id: str
    widget_type: str
    title: str = "Untitled"
    geometry: dict[str, int] = Field(default_factory=lambda: {"x": 0, "y": 0, "width": 600, "height": 350})
    data_sources: list[dict[str, str]] = Field(default_factory=list)
    axes: dict[str, Any] = Field(default_factory=dict)
    time_range: dict[str, Any] = Field(default_factory=lambda: {"mode": "live", "start": None, "end": None})
    analysis: dict[str, bool] = Field(default_factory=dict)
    display: dict[str, Any] = Field(default_factory=dict)


class DashboardModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    schema_version: int = 1
    dashboard_id: str
    name: str = "Untitled Dashboard"
    created_at: datetime
    updated_at: datetime
    widgets: list[WidgetModel] = Field(default_factory=list)