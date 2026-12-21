"""Optional MongoDB client with clear URI validation and diagnostics."""

from typing import Any

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import (
    ConfigurationError,
    OperationFailure,
    PyMongoError,
    ServerSelectionTimeoutError,
)


def validate_mongo_uri(uri: str) -> tuple[bool, str]:
    """Validate that the entered string looks like a MongoDB connection URI."""
    cleaned = (uri or "").strip()
    if not cleaned:
        return False, "Enter a MongoDB connection URI (mongodb:// or mongodb+srv://)."
    if not (cleaned.startswith("mongodb://") or cleaned.startswith("mongodb+srv://")):
        return (
            False,
            "Invalid format: paste a MongoDB connection URI starting with "
            "'mongodb+srv://' or 'mongodb://'. (Note: an Atlas API key alone cannot connect to a database.)",
        )
    if "<password>" in cleaned or "<db_password>" in cleaned:
        return (
            False,
            "Replace <db_password> / <password> in the URI with your actual MongoDB database user password.",
        )
    return True, ""


def describe_mongo_error(exc: Exception) -> str:
    """Return a concise, actionable error message for common MongoDB failures."""
    text = str(exc)
    if isinstance(exc, ConfigurationError):
        return f"URI/DNS configuration error: {text}"
    if isinstance(exc, OperationFailure):
        if "auth" in text.lower() or getattr(exc, "code", None) in {18, 8000}:
            return "Authentication failed. Check your database username and password in the URI."
        return f"Database permission/command error: {text}"
    if isinstance(exc, ServerSelectionTimeoutError):
        if "ssl" in text.lower() or "tls" in text.lower():
            return "TLS/SSL handshake failed. Check network proxy/firewall or certificate settings."
        return (
            "Connection timed out. Check your internet connection, URI hostname, "
            "and MongoDB Atlas Network Access (IP allowlist)."
        )
    if isinstance(exc, PyMongoError):
        return f"MongoDB error: {text}"
    return f"Connection failed: {text}"


class MongoDBClient:
    """Create a MongoDB connection only when the caller explicitly requests it."""

    def __init__(self) -> None:
        self._client: MongoClient[Any] | None = None
        self.database: Database[Any] | None = None
        self.database_name: str = ""
        self.uri: str = ""

    def connect(self, uri: str, database_name: str, timeout_ms: int = 5_000) -> Database[Any]:
        valid, reason = validate_mongo_uri(uri)
        if not valid:
            raise ValueError(reason)
        db_name = (database_name or "").strip()
        if not db_name:
            raise ValueError("Database name is required.")

        client = MongoClient(uri.strip(), serverSelectionTimeoutMS=timeout_ms)
        try:
            client.admin.command("ping")
        except Exception:
            client.close()
            raise
        self.close()
        self._client = client
        self.database = client[db_name]
        self.database_name = db_name
        self.uri = uri.strip()
        return self.database

    def test_connection(
        self,
        uri: str,
        database_name: str,
        timeout_ms: int = 5_000,
    ) -> tuple[bool, str, list[str]]:
        """Ping MongoDB without replacing the currently active connection."""
        valid, reason = validate_mongo_uri(uri)
        if not valid:
            return False, reason, []
        db_name = (database_name or "").strip()
        if not db_name:
            return False, "Database name is required.", []
        client: MongoClient[Any] | None = None
        try:
            client = MongoClient(uri.strip(), serverSelectionTimeoutMS=timeout_ms)
            client.admin.command("ping")
            collections = sorted(client[db_name].list_collection_names())
            return True, f"Ping OK · database '{db_name}' ({len(collections)} collections)", collections
        except Exception as exc:
            return False, describe_mongo_error(exc), []
        finally:
            if client is not None:
                client.close()

    def is_connected(self) -> bool:
        return self._client is not None and self.database is not None

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self.database = None
            self.database_name = ""
            self.uri = ""
