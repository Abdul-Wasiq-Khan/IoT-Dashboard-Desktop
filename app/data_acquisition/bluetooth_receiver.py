"""Bluetooth Low Energy acquisition using bleak."""

import asyncio
from threading import Thread
from typing import Callable
from uuid import UUID

from bleak import BleakClient, BleakScanner

from app.data_processing.data_normalizer import normalize_message


class BluetoothReceiver:
    """Connect to a BLE characteristic and decode newline-delimited JSON."""

    def __init__(
        self,
        callback: Callable[[list], None],
        characteristic_uuid: str,
    ) -> None:
        self.callback = callback
        self.characteristic_uuid = characteristic_uuid
        self._thread: Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    def start(self, address: str) -> None:
        self._thread = Thread(target=self._run, args=(address,), daemon=True)
        self._thread.start()

    def _run(self, address: str) -> None:
        asyncio.run(self._connect(address))

    async def _connect(self, address: str) -> None:
        self._loop = asyncio.get_running_loop()
        stop_event = asyncio.Event()
        self._stop_event = stop_event

        def notification_handler(_: object, data: bytearray) -> None:
            try:
                for line in bytes(data).splitlines():
                    if line:
                        readings = normalize_message(line, "ble")
                        self.callback(readings)
            except Exception:
                return

        try:
            async with BleakClient(address) as client:
                await client.start_notify(UUID(self.characteristic_uuid), notification_handler)
                await stop_event.wait()
        except (Exception, asyncio.CancelledError):
            return

    def stop(self) -> None:
        if self._loop is not None and hasattr(self, "_stop_event"):
            stop_event = getattr(self, "_stop_event")
            self._loop.call_soon_threadsafe(stop_event.set)