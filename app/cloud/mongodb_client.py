"""Optional MongoDB client with local-only-safe behavior."""

from typing import Any

from pymongo import MongoClient
from pymongo.database import Database


class MongoDBClient:
    """Create a MongoDB connection only when the caller explicitly requests it."""

    def __init__(self) -> None:
        self._client: MongoClient[Any] | None = None
        self.database: Database[Any] | None = None

    def connect(self, uri: str, database_name: str, timeout_ms: int = 5_000) -> Database[Any]:
        client = MongoClient(uri, serverSelectionTimeoutMS=timeout_ms)
        client.admin.command("ping")
        self._client = client
        self.database = client[database_name]
        return self.database

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self.database = None