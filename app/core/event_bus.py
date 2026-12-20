"""Small thread-safe typed event bus."""

from collections import defaultdict
from collections.abc import Callable
from threading import RLock
from typing import Any


class EventBus:
    """Publishes serialisable event payloads to registered listeners."""

    def __init__(self) -> None:
        self._listeners: dict[str, list[Callable[..., None]]] = defaultdict(list)
        self._lock = RLock()

    def subscribe(self, event: str, callback: Callable[..., None]) -> Callable[[], None]:
        with self._lock:
            self._listeners[event].append(callback)

        def unsubscribe() -> None:
            with self._lock:
                if callback in self._listeners[event]:
                    self._listeners[event].remove(callback)
        return unsubscribe

    def publish(self, event: str, payload: dict[str, Any] | None = None) -> None:
        with self._lock:
            callbacks = tuple(self._listeners.get(event, []))
        for callback in callbacks:
            callback(payload or {})