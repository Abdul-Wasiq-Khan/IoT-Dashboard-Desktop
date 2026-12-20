"""Application lifecycle and service composition."""

from pathlib import Path

from app.core.event_bus import EventBus
from app.data_processing.data_buffer import DataBuffer
from app.storage.local_database import LocalDatabase
import config


class Application:
    """Composes local services shared by the desktop UI."""

    def __init__(self, database_path: Path | None = None) -> None:
        self.events = EventBus()
        self.buffer = DataBuffer()
        self.database = LocalDatabase(database_path or config.database_path())

    def shutdown(self) -> None:
        self.database.close()