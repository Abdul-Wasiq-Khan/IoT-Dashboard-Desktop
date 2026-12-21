"""USB serial acquisition worker with status callbacks and flat JSON/dict support."""

from threading import Event, Thread
from typing import Callable
import serial

from app.data_processing.data_normalizer import normalize_message, parse_payload_text


class SerialReceiver:
    def __init__(
        self,
        callback: Callable[[list], None],
        status_callback: Callable[[str], None] | None = None,
        state_callback: Callable[[bool, str], None] | None = None,
    ) -> None:
        self.callback = callback
        self.status_callback = status_callback
        self.state_callback = state_callback
        self._thread: Thread | None = None
        self._stop = Event()
        self.connected: bool = False

    def _emit_state(self, connected: bool, message: str) -> None:
        self.connected = connected
        if self.state_callback is not None:
            self.state_callback(connected, message)
        if self.status_callback is not None:
            self.status_callback(message)

    def start(self, port: str, baud: int = 115200) -> None:
        if self._thread and self._thread.is_alive():
            self.stop()
        self._stop.clear()
        self._thread = Thread(target=self._run, args=(port, int(baud)), daemon=True)
        self._thread.start()

    def _run(self, port: str, baud: int) -> None:
        try:
            with serial.Serial(port, baud, timeout=0.5) as connection:
                self._emit_state(True, f"Serial connected · {port} @ {baud}")
                while not self._stop.is_set():
                    line = connection.readline()
                    if line:
                        try:
                            payload = parse_payload_text(line.decode("utf-8", errors="ignore"))
                            readings = normalize_message(
                                payload,
                                "serial",
                                allow_default_device=True,
                                default_device_id=f"serial-{port}",
                                allow_flat_dict=True,
                            )
                            if readings:
                                self.callback(readings)
                        except Exception:
                            continue
            self._emit_state(False, f"Serial disconnected · {port}")
        except serial.SerialException as exc:
            self._emit_state(False, f"Serial error on {port}: {exc}")
        finally:
            self.connected = False

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
