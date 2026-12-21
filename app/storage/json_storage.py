"""Versioned JSON dashboard persistence."""

import json
from datetime import datetime, timezone
from pathlib import Path

from app.models.dashboard_model import DashboardModel


def save_dashboard(path: Path, dashboard: DashboardModel) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = dashboard.model_dump(mode="json")
    document["updated_at"] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")


def load_dashboard(path: Path) -> DashboardModel:
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("dashboard file must contain a JSON object")
    version = document.get("schema_version", 1)
    if version != 1:
        raise ValueError(f"unsupported dashboard schema version: {version}")
    document.setdefault("schema_version", 1)
    return DashboardModel.model_validate(document)
