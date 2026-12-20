"""SQLite persistence for readings and dashboard metadata."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.models.sensor_reading import SensorReading


class LocalDatabase:
    """Authoritative local store with batched parameterised writes."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(str(path), check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._initialize()

    def _initialize(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS schema_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sensor_readings (
                reading_id TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                sensor TEXT NOT NULL,
                value_text TEXT NOT NULL,
                value_numeric REAL,
                unit TEXT,
                device_timestamp TEXT,
                received_timestamp TEXT NOT NULL,
                source TEXT NOT NULL,
                sequence INTEGER,
                metadata_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_reading_device_sensor_time
                ON sensor_readings(device_id, sensor, received_timestamp);
            CREATE TABLE IF NOT EXISTS outbox (
                reading_id TEXT PRIMARY KEY,
                attempts INTEGER NOT NULL DEFAULT 0,
                next_attempt TEXT,
                last_error TEXT,
                FOREIGN KEY(reading_id) REFERENCES sensor_readings(reading_id)
            );
            CREATE TABLE IF NOT EXISTS dashboards (
                dashboard_id TEXT PRIMARY KEY,
                document_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS devices (
                device_id TEXT PRIMARY KEY,
                name TEXT,
                transport TEXT,
                last_seen TEXT,
                metadata_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS archive_manifests (
                archive_id TEXT PRIMARY KEY,
                path TEXT NOT NULL,
                row_count INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                verified INTEGER NOT NULL DEFAULT 0
            );
            """
        )
        self.connection.execute(
            "INSERT OR IGNORE INTO schema_meta(key, value) VALUES (?, ?)", ("schema_version", "1")
        )
        self.connection.commit()

    def insert_readings(self, readings: list[SensorReading]) -> int:
        inserted = 0
        with self.connection:
            for reading in readings:
                numeric = reading.value if isinstance(reading.value, (int, float)) and not isinstance(reading.value, bool) else None
                cursor = self.connection.execute(
                    """
                    INSERT OR IGNORE INTO sensor_readings
                    (reading_id, device_id, sensor, value_text, value_numeric, unit,
                     device_timestamp, received_timestamp, source, sequence, metadata_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reading.reading_id,
                        reading.device_id,
                        reading.sensor,
                        str(reading.value),
                        numeric,
                        reading.unit,
                        reading.device_timestamp.isoformat() if reading.device_timestamp else None,
                        reading.received_timestamp.isoformat(),
                        reading.source,
                        reading.sequence,
                        json.dumps(reading.metadata, ensure_ascii=False),
                    ),
                )
                inserted += cursor.rowcount
                if cursor.rowcount:
                    self.connection.execute(
                        "INSERT OR IGNORE INTO outbox(reading_id) VALUES (?)",
                        (reading.reading_id,),
                    )
        return inserted

    def register_device(
        self,
        device_id: str,
        transport: str,
        name: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO devices(device_id, name, transport, last_seen, metadata_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(device_id) DO UPDATE SET
                    name = excluded.name,
                    transport = excluded.transport,
                    last_seen = excluded.last_seen,
                    metadata_json = excluded.metadata_json
                """,
                (device_id, name or device_id, transport, now, json.dumps(metadata or {})),
            )

    def record_archive(self, path: Path, row_count: int) -> str:
        archive_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO archive_manifests
                    (archive_id, path, row_count, created_at, verified)
                VALUES (?, ?, ?, ?, 1)
                """,
                (archive_id, str(path), row_count, now),
            )
        return archive_id

    def query_readings(
        self,
        device_id: str,
        sensor: str,
        start_iso: str | None = None,
        end_iso: str | None = None,
        limit: int = 50_000,
    ) -> list[SensorReading]:
        clauses = ["device_id = ?", "sensor = ?"]
        params: list[object] = [device_id, sensor]
        if start_iso:
            clauses.append("received_timestamp >= ?")
            params.append(start_iso)
        if end_iso:
            clauses.append("received_timestamp <= ?")
            params.append(end_iso)
        params.append(limit)
        rows = self.connection.execute(
            f"""
            SELECT * FROM sensor_readings
            WHERE {' AND '.join(clauses)}
            ORDER BY received_timestamp ASC
            LIMIT ?
            """,
            params,
        ).fetchall()
        return [
            SensorReading(
                reading_id=row["reading_id"],
                device_id=row["device_id"],
                sensor=row["sensor"],
                value=float(row["value_text"]) if row["value_numeric"] is not None else row["value_text"],
                unit=row["unit"],
                device_timestamp=row["device_timestamp"],
                received_timestamp=row["received_timestamp"],
                source=row["source"],
                sequence=row["sequence"],
                metadata=json.loads(row["metadata_json"]),
            )
            for row in rows
        ]

    def close(self) -> None:
        self.connection.close()