"""Local HTTP receiver for Wi-Fi sensor data."""

from threading import Thread
from typing import Callable

from flask import Flask, jsonify, request
from werkzeug.serving import make_server

from app.core.exceptions import ValidationError
from app.data_processing.data_normalizer import normalize_message


class WiFiReceiver:
    def __init__(self, callback: Callable[[list], None], host: str = "127.0.0.1", port: int = 8765) -> None:
        self.callback = callback
        self.host = host
        self.port = port
        self._thread: Thread | None = None
        self._server = None
        self.app = Flask("iot-dashboard-http")

        @self.app.post("/api/readings")
        def readings():
            if len(request.get_data(cache=False) or b"") > 1_000_000:
                return jsonify({"error": "payload too large"}), 413
            try:
                readings = normalize_message(request.get_json(silent=False), "wifi")
            except (ValidationError, Exception) as exc:
                return jsonify({"error": str(exc)}), 400
            self.callback(readings)
            return jsonify({"accepted": len(readings)}), 202

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        def serve() -> None:
            self._server = make_server(self.host, self.port, self.app, threaded=True)
            self._server.serve_forever()

        self._thread = Thread(target=serve, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None