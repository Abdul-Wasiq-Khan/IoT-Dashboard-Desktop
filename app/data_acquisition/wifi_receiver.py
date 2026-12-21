"""Local HTTP receiver for Wi-Fi sensor data (JSON objects, batches, or flat dicts)."""

import socket
from threading import Event, Thread
from typing import Callable

from flask import Flask, jsonify, request
from werkzeug.serving import make_server

from app.core.exceptions import ValidationError
from app.data_processing.data_normalizer import normalize_message, parse_payload_text


def get_local_ip() -> str:
    """Return this computer's primary LAN IPv4 address, falling back to 127.0.0.1."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))
        ip = sock.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    finally:
        sock.close()
    return ip


class WiFiReceiver:
    """Embedded Flask HTTP server accepting IoT readings on POST /api/readings."""

    def __init__(
        self,
        callback: Callable[[list], None],
        host: str = "0.0.0.0",
        port: int = 8765,
        status_callback: Callable[[str], None] | None = None,
    ) -> None:
        self.callback = callback
        self.status_callback = status_callback
        self.host = host
        self.port = int(port)
        self._thread: Thread | None = None
        self._server = None
        self._ready = Event()
        self.last_error: str | None = None
        self.running: bool = False
        self.app = Flask("iot-dashboard-http")

        @self.app.get("/health")
        def health():
            return jsonify({"status": "ok", "endpoint": "/api/readings", "port": self.port}), 200

        @self.app.post("/api/readings")
        def readings():
            raw_bytes = request.get_data(cache=True) or b""
            if len(raw_bytes) > 1_000_000:
                return jsonify({"error": "payload too large"}), 413
            try:
                payload = request.get_json(silent=True)
                if payload is None:
                    payload = parse_payload_text(raw_bytes.decode("utf-8", errors="strict"))
                remote = request.remote_addr or "wifi-device"
                parsed = normalize_message(
                    payload,
                    "wifi",
                    allow_default_device=True,
                    default_device_id=f"wifi-{remote}",
                    allow_flat_dict=True,
                )
            except (ValidationError, Exception) as exc:
                return jsonify({"error": str(exc)}), 400
            self.callback(parsed)
            return jsonify({"accepted": len(parsed), "keys": sorted({r.sensor for r in parsed})}), 202

    def endpoint_url(self) -> str:
        display_ip = get_local_ip() if self.host == "0.0.0.0" else self.host
        return f"http://{display_ip}:{self.port}/api/readings"

    def _emit_status(self, message: str) -> None:
        if self.status_callback is not None:
            self.status_callback(message)

    def start(self, wait_timeout: float = 2.0) -> bool:
        """Start the HTTP server. Returns True if it bound successfully."""
        if self._thread and self._thread.is_alive() and self.running:
            return True
        self._ready.clear()
        self.last_error = None
        self.running = False

        def serve() -> None:
            try:
                server = make_server(self.host, self.port, self.app, threaded=True)
                self._server = server
                self.port = int(server.server_port)
                self.running = True
                self._ready.set()
                self._emit_status(f"Wi-Fi listening at {self.endpoint_url()}")
                server.serve_forever()
            except OSError as exc:
                self.last_error = f"Could not bind {self.host}:{self.port} ({exc})"
                self.running = False
                self._ready.set()
                self._emit_status(self.last_error)
            except Exception as exc:
                self.last_error = f"Wi-Fi server error: {exc}"
                self.running = False
                self._ready.set()
                self._emit_status(self.last_error)
            finally:
                self.running = False

        self._thread = Thread(target=serve, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=wait_timeout)
        return self.running

    def stop(self) -> None:
        server = self._server
        self._server = None
        self.running = False
        if server is not None:
            try:
                server.shutdown()
            except Exception:
                pass
            try:
                server.server_close()
            except Exception:
                pass
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
        self._emit_status("Wi-Fi receiver stopped")
