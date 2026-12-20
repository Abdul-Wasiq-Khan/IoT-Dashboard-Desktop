"""MongoDB reading upload helpers."""

from typing import Iterable, Any

from pymongo.database import Database

from app.models.sensor_reading import SensorReading


def upload_readings(database: Database[Any], readings: Iterable[SensorReading]) -> int:
    documents = [reading.model_dump(mode="json") for reading in readings]
    if not documents:
        return 0
    collection = database["sensor_readings"]
    collection.create_index("reading_id", unique=True)
    result = collection.insert_many(documents, ordered=False)
    return len(result.inserted_ids)