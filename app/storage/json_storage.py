"""Versioned JSON dashboard persistence."""

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.models.dashboard_model import DashboardModel


def save_dashboard(path: Path, dashboard: DashboardModel) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = dashboard.model_dump(mode="json")
    document["updated_at"] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")


def load_dashboard(path: Path) -> DashboardModel:
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("schema_version") != 1:
        raise ValueError("unsupported dashboard schema version")
    return DashboardModel.model_validate(document)