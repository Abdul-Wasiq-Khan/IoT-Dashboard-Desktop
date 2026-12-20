"""MongoDB sync operations for local readings and dashboards."""

from typing import Any

from pymongo.database import Database

from app.models.dashboard_model import DashboardModel
from app.models.sensor_reading import SensorReading


def upsert_readings(database: Database[Any], readings: list[SensorReading]) -> int:
    collection = database["sensor_readings"]
    collection.create_index("reading_id", unique=True)
    count = 0
    for reading in readings:
        result = collection.replace_one(
            {"reading_id": reading.reading_id},
            reading.model_dump(mode="json"),
            upsert=True,
        )
        count += result.upserted_id is not None or result.modified_count
    return int(count)


def upsert_dashboard(database: Database[Any], dashboard: DashboardModel) -> bool:
    result = database["dashboards"].replace_one(
        {"dashboard_id": dashboard.dashboard_id},
        dashboard.model_dump(mode="json"),
        upsert=True,
    )
    return bool(result.upserted_id is not None or result.modified_count)


def download_dashboard(database: Database[Any], dashboard_id: str) -> DashboardModel | None:
    row = database["dashboards"].find_one(
        {"dashboard_id": dashboard_id},
        {"_id": 0},
    )
    if row is None:
        return None
    return DashboardModel.model_validate(row)