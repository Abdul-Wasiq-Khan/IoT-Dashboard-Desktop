"""Primary PySide6 application window."""

from datetime import datetime, timezone
from pathlib import Path
from threading import Thread
from uuid import uuid4

from PySide6.QtCore import QObject, Signal, Slot, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QInputDialog,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.core.application import Application
from app.cloud.mongodb_auth import delete_uri, load_uri, save_uri
from app.cloud.mongodb_client import MongoDBClient
from app.cloud.mongodb_sync import upsert_readings
from app.cloud.mongodb_sync import download_dashboard
from app.cloud.mongodb_sync import upsert_dashboard
from app.cloud.mongodb_download import download_readings
from app.cloud.sync_manager import SyncManager
from app.data_acquisition.bluetooth_receiver import BluetoothReceiver
from app.data_acquisition.wifi_receiver import WiFiReceiver
from app.data_acquisition.simulation_receiver import SimulationReceiver
from app.data_acquisition.serial_receiver import SerialReceiver
from app.data_processing.data_normalizer import normalize_message
from app.models.dashboard_model import DashboardModel, WidgetModel
from app.models.sensor_reading import SensorReading
from app.storage.csv_exporter import export_readings_csv
from app.storage.json_storage import load_dashboard, save_dashboard
from app.storage.csv_archiver import archive_readings
from app.ui.dialogs.database_dialog import DatabaseDialog
from app.ui.dialogs.connection_dialog import ConnectionDialog
from app.ui.dashboard.dashboard_canvas import DashboardCanvas
from app.ui.dashboard.widget_factory import create_widget
from app.ui.dashboard.layout_manager import widget_geometry, restore_geometry
from app.ui.graphs.graph_widget import GraphWidget
import config
from bleak import BleakScanner


class ReadingBridge(QObject):
    readings_received = Signal(list)
    status_received = Signal(str)
    ble_devices_received = Signal(list)
    dashboard_received = Signal(object)


class MainWindow(QMainWindow):
    """Main dashboard window with live graph and acquisition controls."""

    def __init__(self) -> None:
        super().__init__()
        self.application = Application()
        self.bridge = ReadingBridge()
        self.bridge.readings_received.connect(self._on_readings)
        self.bridge.status_received.connect(self._set_status)
        self.bridge.ble_devices_received.connect(self._choose_ble_device)
        self.bridge.dashboard_received.connect(self._resolve_dashboard_conflict)
        self._ble_characteristic = ""
        self.simulation: SimulationReceiver | None = None
        self.serial: SerialReceiver | None = None
        self.wifi: WiFiReceiver | None = None
        self.ble: BluetoothReceiver | None = None
        self.mongodb = MongoDBClient()
        self.sync_manager = SyncManager(self.application.database)
        self._latest: list[SensorReading] = []
        self._sensor = "temperature"
        self._device = "simulator-01"
        self._active_dashboard: DashboardModel | None = None
        self._mongo_sync_mode = "Upload once"

        self.setWindowTitle("IoT Dashboard Builder")
        self.resize(1100, 700)

        central = QWidget()
        root = QVBoxLayout(central)
        controls = QHBoxLayout()
        self.simulation_button = QPushButton("Start Simulator")
        self.simulation_button.setCheckable(True)
        self.simulation_button.clicked.connect(self._toggle_simulator)
        self.sensor_selector = QComboBox()
        self.sensor_selector.addItems(["temperature", "humidity"])
        self.sensor_selector.currentTextChanged.connect(self._change_sensor)
        controls.addWidget(self.simulation_button)
        controls.addWidget(QLabel("Sensor"))
        controls.addWidget(self.sensor_selector)
        controls.addStretch()
        root.addLayout(controls)

        self.graph = GraphWidget("Live sensor readings")
        self.dashboard_canvas = DashboardCanvas()
        self.dashboard_canvas.add_widget(self.graph)
        root.addWidget(self.dashboard_canvas)
        self.setCentralWidget(central)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Local storage ready")

        file_menu = self.menuBar().addMenu("File")
        export_action = QAction("Export selected data to CSV", self)
        export_action.triggered.connect(self._export_csv)
        file_menu.addAction(export_action)

        import_action = QAction("Import readings JSON/CSV", self)
        import_action.triggered.connect(self._import_file)
        file_menu.addAction(import_action)

        save_readings_action = QAction("Save Readings JSON...", self)
        save_readings_action.triggered.connect(self._save_readings_json)
        file_menu.addAction(save_readings_action)

        save_action = QAction("Save Dashboard...", self)
        save_action.triggered.connect(self._save_dashboard)
        file_menu.addAction(save_action)

        load_action = QAction("Load Dashboard...", self)
        load_action.triggered.connect(self._load_dashboard)
        file_menu.addAction(load_action)

        tools_menu = self.menuBar().addMenu("Tools")
        serial_action = QAction("Connect USB Serial...", self)
        serial_action.triggered.connect(self._connect_serial)
        tools_menu.addAction(serial_action)

        wifi_action = QAction("Start Wi-Fi HTTP Receiver", self)
        wifi_action.setCheckable(True)
        wifi_action.triggered.connect(self._toggle_wifi)
        tools_menu.addAction(wifi_action)

        ble_action = QAction("Connect Bluetooth (BLE)...", self)
        ble_action.triggered.connect(self._connect_ble)
        tools_menu.addAction(ble_action)

        cloud_action = QAction("Configure MongoDB...", self)
        cloud_action.triggered.connect(self._configure_mongodb)
        tools_menu.addAction(cloud_action)

        sync_action = QAction("Sync MongoDB Now", self)
        sync_action.triggered.connect(self._sync_mongodb)
        tools_menu.addAction(sync_action)

        download_action = QAction("Download MongoDB Readings", self)
        download_action.triggered.connect(self._download_mongodb)
        tools_menu.addAction(download_action)

        upload_dashboard_action = QAction("Upload Dashboard to MongoDB", self)
        upload_dashboard_action.triggered.connect(self._upload_dashboard)
        tools_menu.addAction(upload_dashboard_action)

        download_dashboard_action = QAction("Download Dashboard from MongoDB...", self)
        download_dashboard_action.triggered.connect(self._download_dashboard)
        tools_menu.addAction(download_dashboard_action)

        archive_action = QAction("Archive Selected Readings...", self)
        archive_action.triggered.connect(self._archive_readings)
        tools_menu.addAction(archive_action)

        dashboard_menu = self.menuBar().addMenu("Dashboard")
        for widget_type, label in [
            ("line_graph", "Add Line Graph"),
            ("numeric_card", "Add Numeric Card"),
            ("gauge", "Add Gauge"),
            ("statistics", "Add Statistics"),
            ("alert", "Add Alert"),
        ]:
            action = QAction(label, self)
            action.triggered.connect(lambda checked=False, kind=widget_type: self._add_widget(kind))
            dashboard_menu.addAction(action)

        self.status.showMessage(
            f"Database: {self.application.database.path}",
        )

        self.archive_timer = QTimer(self)
        self.archive_timer.setInterval(60 * 60 * 1000)
        self.archive_timer.timeout.connect(self._automatic_archive_check)
        self.archive_timer.start()

        self.mongo_auto_timer = QTimer(self)
        self.mongo_auto_timer.setInterval(30_000)
        self.mongo_auto_timer.timeout.connect(self._sync_mongodb)

    def _publish_readings(self, readings: list[SensorReading]) -> None:
        self.bridge.readings_received.emit(readings)

    @Slot(list)
    def _on_readings(self, readings: list[SensorReading]) -> None:
        inserted = self.application.database.insert_readings(readings)
        for reading in readings:
            self.application.database.register_device(
                reading.device_id,
                reading.source,
                metadata=reading.metadata,
            )
        self.application.buffer.append(readings)
        self.application.events.publish("reading.accepted", {"readings": [r.model_dump(mode="json") for r in readings]})
        self._latest.extend(readings)
        if len(self._latest) > 50_000:
            self._latest = self._latest[-50_000:]
        filtered = [
            reading
            for reading in self._latest
            if reading.sensor == self._sensor and reading.device_id == self._device
        ]
        self.graph.update_readings(filtered)
        for frame in self.dashboard_canvas.frames:
            layout = frame.layout()
            if layout is None or layout.count() == 0:
                continue
            child = layout.itemAt(0).widget()
            if isinstance(child, GraphWidget):
                configured_device = child.settings.get("device_id")
                configured_sensor = child.settings.get("sensor")
                graph_readings = [
                    reading for reading in self._latest
                    if (
                        not configured_device
                        or reading.device_id == configured_device
                    )
                    and (
                        not configured_sensor
                        or reading.sensor == configured_sensor
                    )
                ]
                child.update_readings(graph_readings)
        self.status.showMessage(f"Received {len(readings)} readings; {inserted} newly stored")

    @Slot(str)
    def _set_status(self, message: str) -> None:
        self.status.showMessage(message)

    @Slot(list)
    def _choose_ble_device(self, choices: list[str]) -> None:
        choice, accepted = QInputDialog.getItem(
            self,
            "Bluetooth Device",
            "Choose a BLE device:",
            choices,
            0,
            False,
        )
        if not accepted:
            return
        address = choice.split(" - ", 1)[0]
        self.ble = BluetoothReceiver(self._publish_readings, self._ble_characteristic)
        self.ble.start(address)
        self.status.showMessage(f"Connecting to BLE device {address}")

    def _toggle_simulator(self, checked: bool) -> None:
        if checked:
            self._device = "simulator-01"
            self.simulation = SimulationReceiver(self._publish_readings)
            self.simulation.start()
            self.simulation_button.setText("Stop Simulator")
            self.status.showMessage("Simulator running")
        else:
            if self.simulation:
                self.simulation.stop()
            self.simulation_button.setText("Start Simulator")
            self.status.showMessage("Simulator stopped")

    def _change_sensor(self, sensor: str) -> None:
        self._sensor = sensor
        filtered = [
            reading
            for reading in self._latest
            if reading.sensor == sensor and reading.device_id == self._device
        ]
        self.graph.update_readings(filtered)

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "readings.csv", "CSV Files (*.csv)")
        if not path:
            return
        readings = [reading for reading in self._latest if reading.sensor == self._sensor]
        count = export_readings_csv(Path(path), readings)
        self.status.showMessage(f"Exported {count} readings")

    def _save_readings_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Readings JSON",
            "readings.json",
            "JSON Files (*.json)",
        )
        if not path:
            return
        import json

        readings = [
            reading for reading in self._latest
            if reading.sensor == self._sensor and reading.device_id == self._device
        ]
        document = {
            "schema_version": 1,
            "device_id": self._device,
            "readings": [reading.model_dump(mode="json") for reading in readings],
        }
        Path(path).write_text(
            json.dumps(document, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self.status.showMessage(f"Saved {len(readings)} readings to {path}")

    def _import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Readings",
            "",
            "Reading Files (*.json *.csv)",
        )
        if not path:
            return
        imported: list[SensorReading] = []
        rejected = 0
        file_path = Path(path)
        try:
            if file_path.suffix.lower() == ".json":
                import json

                document = json.loads(file_path.read_text(encoding="utf-8"))
                try:
                    imported = normalize_message(document, "import")
                except Exception:
                    rejected += 1
            else:
                import csv

                with file_path.open("r", newline="", encoding="utf-8-sig") as handle:
                    for row in csv.DictReader(handle):
                        try:
                            imported.extend(
                                normalize_message(
                                    {
                                        "device_id": row.get("device_id") or row.get("device"),
                                        "sensor": row.get("sensor"),
                                        "value": float(row["value"]),
                                        "unit": row.get("unit"),
                                        "timestamp": row.get("timestamp") or row.get("ts"),
                                    },
                                    "import",
                                )
                            )
                        except Exception:
                            rejected += 1
            if imported:
                self._publish_readings(imported)
            QMessageBox.information(
                self,
                "Import Complete",
                f"Accepted: {len(imported)}\nRejected: {rejected}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Import Failed", str(exc))

    def _connect_serial(self) -> None:
        import serial.tools.list_ports

        ports = list(serial.tools.list_ports.comports())
        if not ports:
            QMessageBox.warning(self, "Serial Connection", "No serial ports were found.")
            return
        choices = [f"{port.device} - {port.description}" for port in ports]
        choice, accepted = QInputDialog.getItem(
            self,
            "Serial Port",
            "Choose a serial port:",
            choices,
            0,
            False,
        )
        if not accepted:
            return
        port = next(port for port in ports if choice.startswith(port.device))
        self._device = "serial-device"
        self.serial = SerialReceiver(self._publish_readings)
        self.serial.start(port.device)
        self.status.showMessage(f"Connecting to serial port {port.device}")

    def _toggle_wifi(self, checked: bool) -> None:
        if checked:
            self.wifi = WiFiReceiver(self._publish_readings)
            self.wifi.start()
            self.status.showMessage("Wi-Fi receiver started at http://127.0.0.1:8765")
        else:
            if self.wifi:
                self.wifi.stop()
                self.wifi = None
            self.status.showMessage("Wi-Fi receiver stopped")

    def _save_dashboard(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Dashboard",
            str(config.data_directory() / "dashboards" / "dashboard-001.json"),
            "Dashboard JSON (*.json)",
        )
        if not path:
            return
        now = datetime.now(timezone.utc)
        dashboard_id = self._active_dashboard.dashboard_id if self._active_dashboard else str(uuid4())
        created_at = self._active_dashboard.created_at if self._active_dashboard else now
        canvas_widgets = []
        for index, frame in enumerate(self.dashboard_canvas.frames):
            child = frame.layout().itemAt(0).widget()
            title = getattr(child, "title_label", None)
            title_text = title.text() if title is not None else f"Widget {index + 1}"
            widget_type = "line_graph"
            data_sources = [{"device_id": self._device, "sensor": self._sensor}]
            axes = {}
            time_range = {"mode": "live", "start": None, "end": None}
            analysis = {}
            display = {}
            if isinstance(child, GraphWidget):
                settings = child.settings
                data_sources = [{
                    "device_id": settings.get("device_id") or self._device,
                    "sensor": settings.get("sensor") or self._sensor,
                }]
                axes = {"x_field": settings["x_axis"], "y_field": settings["y_axis"]}
                time_range = child.time_range
                analysis = {
                    "mean": settings["mean"],
                    "minimum": settings["minimum"],
                    "maximum": settings["maximum"],
                    "standard_deviation": settings["standard_deviation"],
                    "rate_of_change": settings["rate_of_change"],
                }
            else:
                widget_type = getattr(child, "widget_type", "widget")
            canvas_widgets.append(
                WidgetModel(
                    widget_id=f"widget-{index + 1}",
                    widget_type=widget_type,
                    title=title_text,
                    geometry=widget_geometry(frame),
                    data_sources=data_sources,
                    axes=axes,
                    time_range=time_range,
                    analysis=analysis,
                    display=display,
                )
            )
        dashboard = DashboardModel(
            dashboard_id=dashboard_id,
            name=Path(path).stem,
            created_at=created_at,
            updated_at=now,
            widgets=canvas_widgets,
        )
        save_dashboard(Path(path), dashboard)
        self._active_dashboard = dashboard
        self.status.showMessage(f"Dashboard saved: {path}")

    def _load_dashboard(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Dashboard",
            str(config.data_directory() / "dashboards"),
            "Dashboard JSON (*.json)",
        )
        if not path:
            return
        try:
            dashboard = load_dashboard(Path(path))
            self.dashboard_canvas.clear()
            for model in dashboard.widgets:
                widget = create_widget(model)
                if isinstance(widget, GraphWidget):
                    source = model.data_sources[0] if model.data_sources else {}
                    settings = {
                        "title": model.title,
                        "device_id": source.get("device_id", ""),
                        "sensor": source.get("sensor", ""),
                        "x_axis": model.axes.get("x_field", "timestamp"),
                        "y_axis": model.axes.get("y_field", "value"),
                        **model.analysis,
                    }
                    widget.configure(settings)
                    widget.time_range = model.time_range
                self.dashboard_canvas.add_widget(widget)
                frame = self.dashboard_canvas.frames[-1]
                restore_geometry(frame, model.geometry)
                if model.data_sources:
                    self._device = model.data_sources[0].get("device_id", self._device)
                    self._sensor = model.data_sources[0].get("sensor", self._sensor)
                    if self._sensor in ["temperature", "humidity"]:
                        self.sensor_selector.setCurrentText(self._sensor)
            self._active_dashboard = dashboard
            self.status.showMessage(f"Dashboard loaded: {dashboard.name}")
        except Exception as exc:
            QMessageBox.critical(self, "Load Failed", str(exc))

    def _connect_ble(self) -> None:
        dialog = ConnectionDialog(
            "Bluetooth LE Characteristic",
            {"Characteristic UUID": ""},
            self,
        )
        if dialog.exec() != dialog.Accepted:
            return
        characteristic = dialog.values()["Characteristic UUID"]
        if not characteristic:
            QMessageBox.warning(self, "Bluetooth", "Characteristic UUID is required.")
            return
        self._ble_characteristic = characteristic

        def discover() -> None:
            try:
                import asyncio
                devices = asyncio.run(BleakScanner.discover(timeout=5.0))
                choices = [
                    f"{device.address} - {device.name or 'Unknown device'}"
                    for device in devices
                ]
                if not choices:
                    self.bridge.status_received.emit("No Bluetooth LE devices found")
                    return
                self.bridge.ble_devices_received.emit(choices)
            except Exception as exc:
                self.bridge.status_received.emit(f"Bluetooth scan failed: {exc}")

        Thread(target=discover, daemon=True).start()

    def _configure_mongodb(self) -> None:
        saved_uri = load_uri("default") or ""
        dialog = DatabaseDialog(saved_uri, "iot_dashboard", self)
        if dialog.exec() != dialog.Accepted:
            return
        uri, database_name = dialog.values()
        self._mongo_sync_mode = dialog.sync_mode_value()
        if not uri:
            delete_uri("default")
            QMessageBox.information(self, "MongoDB", "Cloud connection removed.")
            return
        try:
            save_uri("default", uri)
            self.mongodb.connect(uri, database_name)
            self.status.showMessage(f"MongoDB connected: {database_name}")
            choice = QMessageBox.question(
                self,
                "Restore MongoDB Data",
                "MongoDB is connected. Download saved readings and dashboards now?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if choice == QMessageBox.Yes:
                self._download_mongodb()
            if self._mongo_sync_mode == "Auto update":
                self.mongo_auto_timer.start(30_000)
        except Exception as exc:
            QMessageBox.critical(self, "MongoDB Connection Failed", str(exc))

    def _sync_mongodb(self) -> None:
        if self.mongodb.database is None:
            QMessageBox.warning(self, "MongoDB", "Configure MongoDB before synchronising.")
            return

        def worker() -> None:
            try:
                pending = self.sync_manager.pending_readings()
                count = upsert_readings(self.mongodb.database, pending)
                self.sync_manager.mark_synced(pending)
                self.bridge.status_received.emit(f"MongoDB sync complete: {count} readings")
            except Exception as exc:
                self.bridge.status_received.emit(f"MongoDB sync failed: {exc}")

        Thread(target=worker, daemon=True).start()

    def _download_mongodb(self) -> None:
        if self.mongodb.database is None:
            QMessageBox.warning(self, "MongoDB", "Configure MongoDB before downloading.")
            return

        def worker() -> None:
            try:
                readings = download_readings(self.mongodb.database)
                inserted = self.application.database.insert_readings(readings)
                self._publish_readings(readings)
                self.bridge.status_received.emit(
                    f"Downloaded {len(readings)} readings; {inserted} newly stored"
                )
            except Exception as exc:
                self.bridge.status_received.emit(f"MongoDB download failed: {exc}")

        Thread(target=worker, daemon=True).start()

    def _upload_dashboard(self) -> None:
        if self.mongodb.database is None:
            QMessageBox.warning(self, "MongoDB", "Configure MongoDB before uploading.")
            return
        if self._active_dashboard is None:
            choice = QMessageBox.question(
                self,
                "Save Dashboard",
                "No dashboard is active. Save this dashboard locally before uploading?",
            )
            if choice != QMessageBox.Yes:
                return
            self._save_dashboard()
        if self._active_dashboard is None:
            return

        def worker() -> None:
            try:
                upsert_dashboard(self.mongodb.database, self._active_dashboard)
                self.bridge.status_received.emit("Dashboard uploaded to MongoDB")
            except Exception as exc:
                self.bridge.status_received.emit(f"Dashboard upload failed: {exc}")

        Thread(target=worker, daemon=True).start()

    def _download_dashboard(self) -> None:
        if self.mongodb.database is None:
            QMessageBox.warning(self, "MongoDB", "Configure MongoDB before downloading.")
            return
        dashboard_id, accepted = QInputDialog.getText(
            self,
            "Cloud Dashboard",
            "Dashboard ID:",
            text=self._active_dashboard.dashboard_id if self._active_dashboard else "",
        )
        if not accepted or not dashboard_id.strip():
            return

        def worker() -> None:
            try:
                cloud = download_dashboard(self.mongodb.database, dashboard_id.strip())
                if cloud is None:
                    self.bridge.status_received.emit("Dashboard not found in MongoDB")
                    return
                self.bridge.dashboard_received.emit(cloud)
            except Exception as exc:
                self.bridge.status_received.emit(f"Dashboard download failed: {exc}")

        Thread(target=worker, daemon=True).start()

    @Slot(object)
    def _resolve_dashboard_conflict(self, cloud: DashboardModel) -> None:
        if self._active_dashboard is None:
            self._restore_dashboard_model(cloud)
            return
        local_updated = self._active_dashboard.updated_at
        cloud_updated = cloud.updated_at
        if local_updated == cloud_updated:
            self._restore_dashboard_model(cloud)
            return

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("Dashboard Conflict")
        box.setText(
            "The local and cloud dashboards have different update times.\n"
            "Choose which copy should remain active."
        )
        box.addButton("Keep Local", QMessageBox.AcceptRole)
        cloud_button = box.addButton("Use Cloud", QMessageBox.DestructiveRole)
        cancel_button = box.addButton("Cancel", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is cloud_button:
            self._restore_dashboard_model(cloud)
        elif box.clickedButton() is cancel_button:
            self.status.showMessage("Dashboard conflict cancelled")
        else:
            self.status.showMessage("Kept local dashboard")

    def _restore_dashboard_model(self, dashboard: DashboardModel) -> None:
        self.dashboard_canvas.clear()
        for model in dashboard.widgets:
            widget = create_widget(model)
            if isinstance(widget, GraphWidget):
                source = model.data_sources[0] if model.data_sources else {}
                widget.configure({
                    "title": model.title,
                    "device_id": source.get("device_id", ""),
                    "sensor": source.get("sensor", ""),
                    "x_axis": model.axes.get("x_field", "timestamp"),
                    "y_axis": model.axes.get("y_field", "value"),
                    **model.analysis,
                })
                widget.time_range = model.time_range
            self.dashboard_canvas.add_widget(widget)
            restore_geometry(self.dashboard_canvas.frames[-1], model.geometry)
        self._active_dashboard = dashboard
        self.status.showMessage(f"Loaded cloud dashboard: {dashboard.name}")

    def _add_widget(self, widget_type: str) -> None:
        now = datetime.now(timezone.utc)
        model = WidgetModel(
            widget_id=str(uuid4()),
            widget_type=widget_type,
            title=widget_type.replace("_", " ").title(),
            data_sources=[{"device_id": self._device, "sensor": self._sensor}],
        )
        widget = create_widget(model)
        if hasattr(self, "dashboard_canvas"):
            self.dashboard_canvas.add_widget(widget)
        else:
            root = self.centralWidget().layout()
            root.addWidget(widget)
        self.status.showMessage(f"Added {model.title}")

    def _archive_readings(self) -> None:
        selected = [
            reading
            for reading in self._latest
            if reading.sensor == self._sensor and reading.device_id == self._device
        ]
        if not selected:
            QMessageBox.information(self, "Archive", "No readings are available to archive.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Archive Readings",
            str(config.data_directory() / "archives" / f"{self._device}-{self._sensor}.csv"),
            "CSV Files (*.csv)",
        )
        if not path:
            return
        count = archive_readings(Path(path), selected)
        self.application.database.record_archive(Path(path), count)
        self.status.showMessage(f"Verified archive with {count} readings")

    def _automatic_archive_check(self) -> None:
        archive_threshold = 100_000
        if len(self._latest) < archive_threshold:
            return
        archive_dir = config.data_directory() / "archives"
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        path = archive_dir / f"automatic-{timestamp}.csv"
        count = archive_readings(path, self._latest)
        self.application.database.record_archive(path, count)

    def closeEvent(self, event) -> None:
        if self.simulation:
            self.simulation.stop()
        if self.serial:
            self.serial.stop()
        if self.ble:
            self.ble.stop()
        if self.wifi:
            self.wifi.stop()
        self.mongodb.close()
        self.application.shutdown()
        super().closeEvent(event)