"""Bluetooth Low Energy acquisition using bleak with chunk buffering and status callbacks."""

import asyncio
from threading import Thread
from typing import Callable
from uuid import UUID

from bleak import BleakClient

from app.data_processing.data_normalizer import normalize_message, parse_payload_text


DEFAULT_SERVICE_UUID = "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
DEFAULT_CHARACTERISTIC_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26a8"


def decode_ble_buffer(buffer: str, chunk: bytes | bytearray, device_address: str = "ble-device") -> tuple[list, str]:
    """Extract complete JSON/dict messages from a BLE notification byte stream.

    Returns (list_of_readings, remaining_buffer).
    """
    text = buffer + bytes(chunk).decode("utf-8", errors="ignore")
    readings: list = []

    # Fast path: newline-delimited frames
    while "\n" in text:
        line, text = text.split("\n", 1)
        line = line.strip()
        if not line:
            continue
        try:
            payload = parse_payload_text(line)
            readings.extend(
                normalize_message(
                    payload,
                    "ble",
                    allow_default_device=True,
                    default_device_id=device_address,
                    allow_flat_dict=True,
                )
            )
        except Exception:
            continue

    # Standalone complete JSON/dict object with no trailing newline
    stripped = text.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        try:
            payload = parse_payload_text(stripped)
            readings.extend(
                normalize_message(
                    payload,
                    "ble",
                    allow_default_device=True,
                    default_device_id=device_address,
                    allow_flat_dict=True,
                )
            )
            text = ""
        except Exception:
            # Keep buffering if the packet was incomplete or malformed up to a sane cap
            if len(text) > 16_384:
                text = ""
    elif len(text) > 16_384:
        text = ""

    return readings, text


class BluetoothReceiver:
    """Connect to a BLE characteristic and decode JSON/dict sensor messages."""

    def __init__(
        self,
        callback: Callable[[list], None],
        characteristic_uuid: str = DEFAULT_CHARACTERISTIC_UUID,
        status_callback: Callable[[str], None] | None = None,
        state_callback: Callable[[bool, str], None] | None = None,
    ) -> None:
        self.callback = callback
        self.characteristic_uuid = characteristic_uuid.strip()
        self.status_callback = status_callback
        self.state_callback = state_callback
        self._thread: Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop_event: asyncio.Event | None = None
        self._buffer: str = ""
        self.connected: bool = False

    def _emit_status(self, message: str) -> None:
        if self.status_callback is not None:
            self.status_callback(message)

    def _emit_state(self, connected: bool, message: str) -> None:
        self.connected = connected
        if self.state_callback is not None:
            self.state_callback(connected, message)
        self._emit_status(message)

    def start(self, address: str) -> None:
        if self._thread and self._thread.is_alive():
            self.stop()
        self._buffer = ""
        self._thread = Thread(target=self._run, args=(address,), daemon=True)
        self._thread.start()

    def _run(self, address: str) -> None:
        asyncio.run(self._connect(address))

    async def _connect(self, address: str) -> None:
        self._loop = asyncio.get_running_loop()
        stop_event = asyncio.Event()
        self._stop_event = stop_event

        try:
            char_uuid = str(UUID(self.characteristic_uuid))
        except ValueError:
            self._emit_state(False, f"Invalid BLE Characteristic UUID: {self.characteristic_uuid}")
            return

        def notification_handler(_: object, data: bytearray) -> None:
            readings, self._buffer = decode_ble_buffer(self._buffer, data, device_address=address)
            if readings:
                self.callback(readings)

        def disconnected_handler(_: object) -> None:
            self._emit_state(False, f"BLE disconnected: {address}")
            if self._loop is not None and not stop_event.is_set():
                self._loop.call_soon_threadsafe(stop_event.set)

        try:
            self._emit_status(f"Connecting to BLE device {address}...")
            async with BleakClient(
                address,
                disconnected_callback=disconnected_handler,
                timeout=12.0,
            ) as client:
                await client.start_notify(char_uuid, notification_handler)
                self._emit_state(True, f"BLE connected · {address}")
                await stop_event.wait()
                try:
                    await client.stop_notify(char_uuid)
                except Exception:
                    pass
        except asyncio.CancelledError:
            self._emit_state(False, "BLE connection cancelled")
        except Exception as exc:
            self._emit_state(False, f"BLE connection failed: {exc}")
        finally:
            self.connected = False
            self._stop_event = None
            self._loop = None

    def stop(self) -> None:
        loop = self._loop
        stop_event = self._stop_event
        if loop is not None and stop_event is not None:
            try:
                loop.call_soon_threadsafe(stop_event.set)
            except RuntimeError:
                pass
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
        if self.connected:
            self._emit_state(False, "BLE disconnected")
