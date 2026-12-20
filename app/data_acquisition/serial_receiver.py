"""USB serial acquisition worker."""

from threading import Event, Thread
from typing import Callable
import serial

from app.data_processing.data_normalizer import normalize_message


class SerialReceiver:
    def __init__(self, callback: Callable[[list], None]) -> None:
        self.callback = callback
        self._thread: Thread | None = None
        self._stop = Event()

    def start(self, port: str, baud: int = 115200) -> None:
        self._stop.clear()
        self._thread = Thread(target=self._run, args=(port, baud), daemon=True)
        self._thread.start()

    def _run(self, port: str, baud: int) -> None:
        try:
            with serial.Serial(port, baud, timeout=0.5) as connection:
                while not self._stop.is_set():
                    line = connection.readline()
                    if line:
                        try:
                            self.callback(normalize_message(line, "serial"))
                        except Exception:
                            continue
        except serial.SerialException:
            return

    def stop(self) -> None:
        self._stop.set()