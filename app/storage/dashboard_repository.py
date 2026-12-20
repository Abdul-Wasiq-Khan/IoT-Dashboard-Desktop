"""SQLite-backed dashboard repository."""

import json
import sqlite3
from pathlib import Path

from app.models.dashboard_model import DashboardModel


class DashboardRepository:
    """Save, load, list, and delete versioned dashboard documents."""

    def __init__(self, database_path: Path) -> None:
        self.connection = sqlite3.connect(str(database_path), check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        with self.connection:
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS dashboards (
                    dashboard_id TEXT PRIMARY KEY,
                    document_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def save(self, dashboard: DashboardModel) -> None:
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO dashboards(dashboard_id, document_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(dashboard_id) DO UPDATE SET
                    document_json = excluded.document_json,
                    updated_at = excluded.updated_at
                """,
                (
                    dashboard.dashboard_id,
                    json.dumps(dashboard.model_dump(mode="json"), ensure_ascii=False),
                    dashboard.updated_at.isoformat(),
                ),
            )

    def load(self, dashboard_id: str) -> DashboardModel:
        row = self.connection.execute(
            "SELECT document_json FROM dashboards WHERE dashboard_id = ?", (dashboard_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"dashboard not found: {dashboard_id}")
        document = json.loads(row["document_json"])
        if document.get("schema_version") != 1:
            raise ValueError("unsupported dashboard schema version")
        return DashboardModel.model_validate(document)

    def list_dashboards(self) -> list[str]:
        rows = self.connection.execute(
            "SELECT dashboard_id FROM dashboards ORDER BY updated_at DESC"
        ).fetchall()
        return [row["dashboard_id"] for row in rows]

    def close(self) -> None:
        self.connection.close()