"""Primary PySide6 application window styled as a dark-navy dashboard builder."""

from datetime import datetime, timezone
import json
from pathlib import Path
from threading import Thread
from uuid import uuid4

from bleak import BleakScanner
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT
from PySide6.QtCore import QObject, QSize, QStandardPaths, Qt, QTimer, Signal, Slot
from PySide6.QtGui import QAction, QColor, QFont, QFontDatabase, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.cloud.mongodb_auth import load_uri, save_uri
from app.cloud.mongodb_client import MongoDBClient, describe_mongo_error
from app.cloud.mongodb_download import download_readings
from app.cloud.mongodb_sync import download_dashboard, upsert_dashboard, upsert_readings
from app.cloud.sync_manager import SyncManager
from app.core.application import Application
from app.data_acquisition.bluetooth_receiver import (
    DEFAULT_CHARACTERISTIC_UUID,
    BluetoothReceiver,
)
from app.data_acquisition.serial_receiver import SerialReceiver
from app.data_acquisition.simulation_receiver import (
    SCENARIOS as SIM_SCENARIOS,
    SimulationReceiver,
    generate_burst,
)
from app.data_acquisition.wifi_receiver import WiFiReceiver, get_local_ip
from app.data_processing.data_normalizer import normalize_message, parse_payload_text
from app.models.dashboard_model import DashboardModel, WidgetModel
from app.models.sensor_reading import SensorReading
from app.storage.csv_archiver import archive_readings
from app.storage.csv_exporter import export_readings_csv
from app.storage.json_storage import load_dashboard, save_dashboard
from app.ui.chart_icons import chart_icon
from app.ui.dashboard.dashboard_canvas import DashboardCanvas, DashboardFrame
from app.ui.dashboard.layout_manager import restore_geometry, widget_geometry
from app.ui.dashboard.widget_factory import create_widget
from app.ui.dialogs.help_guide_dialog import ConnectionGuideDialog
from app.ui.dialogs.paste_data_dialog import PasteDataDialog
from app.ui.graphs.graph_settings import CHART_TYPE_OPTIONS
from app.ui.graphs.graph_widget import GraphWidget
import config


# Clean dark QSS matching the scientific dark-navy PyQt + Matplotlib reference UI
MAIN_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #0d1321;
    color: #e2e8f0;
    font-size: 12px;
}
QMenuBar {
    background-color: #0b1120;
    color: #e2e8f0;
    border-bottom: 1px solid #1e2a3d;
    padding: 3px 6px;
}
QMenuBar::item:selected, QMenu::item:selected {
    background-color: #1c2a44;
    color: #f8fafc;
}
QMenu {
    background-color: #0f172a;
    color: #e2e8f0;
    border: 1px solid #2b3c58;
}
QScrollArea#sidebarScroll, QScrollArea#dashboardScroll {
    background-color: #0d1321;
    border: none;
}
QFrame#sidebarContainer {
    background-color: #0d1321;
    border-right: 1px solid #1e2a3d;
}
QScrollBar:vertical {
    background: #0b1120;
    width: 9px;
    margin: 2px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #2b3c58;
    min-height: 28px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #38bdf8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #0b1120;
    height: 9px;
    margin: 2px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: #2b3c58;
    min-width: 28px;
    border-radius: 4px;
}
QGroupBox {
    background-color: #10192b;
    border: 1px solid #263854;
    border-radius: 8px;
    margin-top: 10px;
    padding: 12px 10px 10px 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 5px;
    color: #60a5fa;
    background-color: #0d1321;
    font-size: 11px;
    font-weight: 700;
}
QFrame#topToolbarCard {
    background-color: #10192b;
    border: 1px solid #263854;
    border-radius: 8px;
}
QFrame#dashboardWidget {
    background-color: #0d1321;
    border: 1px solid #263854;
    border-radius: 8px;
}
QFrame#dashboardWidget[selected="true"] {
    border: 1.5px solid #38bdf8;
}
QWidget#resizeHandle {
    background: #38bdf8;
    border: 1px solid #bae6fd;
    border-radius: 2px;
}
QLabel#emptyDashboard {
    color: #64748b;
    font-size: 14px;
    background: transparent;
}
QLabel#readoutPrimary {
    color: #e2e8f0;
    font-size: 12px;
    font-weight: 600;
}
QLabel#readoutSecondary {
    color: #94a3b8;
    font-size: 11px;
}
QLabel#fieldLabel {
    color: #cbd5e1;
    font-size: 11px;
}
QLineEdit, QComboBox, QSpinBox {
    background-color: #0a101d;
    color: #f1f5f9;
    border: 1px solid #253652;
    border-radius: 6px;
    padding: 5px 8px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #38bdf8;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox QAbstractItemView {
    background-color: #0f172a;
    color: #e2e8f0;
    selection-background-color: #0284c7;
    border: 1px solid #2b3c58;
}
QPushButton {
    background-color: #162238;
    color: #e2e8f0;
    border: 1px solid #283a56;
    border-radius: 6px;
    padding: 6px 10px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #1e2f4d;
    border-color: #38bdf8;
}
QPushButton:disabled {
    color: #64748b;
    border-color: #1e2a3d;
    background-color: #10192b;
}
QPushButton#primaryAction {
    background-color: #0275b8;
    color: #f8fafc;
    border: none;
    border-radius: 7px;
    padding: 10px 14px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#primaryAction:hover {
    background-color: #0385cf;
}
QPushButton#primaryAction:pressed {
    background-color: #015e96;
}
QPushButton#helpButton {
    background-color: #17253f;
    color: #5fd3e6;
    border: 1px solid #2b4166;
    border-radius: 10px;
    font-weight: 700;
    font-size: 11px;
    padding: 0px;
}
QPushButton#helpButton:hover {
    background-color: #0284c7;
    color: #ffffff;
    border-color: #5fd3e6;
}
QPushButton#chartBtn {
    background-color: #0d1628;
    border: 1px solid #243550;
    border-radius: 6px;
    padding: 7px 8px;
    text-align: left;
    font-size: 11px;
    color: #e2e8f0;
}
QPushButton#chartBtn:hover {
    background-color: #162642;
    border-color: #5fd3e6;
}
QPushButton#miniConnect {
    background-color: #0275b8;
    color: #f8fafc;
    border: none;
    border-radius: 6px;
    padding: 6px 10px;
    font-weight: 600;
}
QPushButton#miniConnect:hover {
    background-color: #0385cf;
}
QToolBar {
    background: transparent;
    border: none;
    spacing: 4px;
}
QToolButton {
    background-color: #142038;
    border: 1px solid #253652;
    border-radius: 5px;
    padding: 3px;
    color: #f1f5f9;
}
QToolButton:hover {
    background-color: #1e3154;
    border-color: #38bdf8;
}
QStatusBar {
    background-color: #0b1120;
    color: #94a3b8;
    border-top: 1px solid #1e2a3d;
}
"""


def _remove_mpl_toolbar(toolbar: NavigationToolbar2QT, toolbar_slot: QHBoxLayout) -> None:
    if toolbar.canvas.toolbar is toolbar:
        toolbar.canvas.toolbar = None
    toolbar_slot.removeWidget(toolbar)
    toolbar.deleteLater()


class ReadingBridge(QObject):
    readings_received = Signal(list)
    status_received = Signal(str)
    ble_devices_received = Signal(list)
    ble_state_received = Signal(bool, str)
    serial_state_received = Signal(bool, str)
    dashboard_received = Signal(object)
    cloud_restore_received = Signal(object, object)
    mongo_connection_received = Signal(bool, str)
    mongo_test_received = Signal(bool, str)


class MainWindow(QMainWindow):
    """Main dark-navy IoT Dashboard Builder window."""

    graph_palette = CHART_TYPE_OPTIONS

    def __init__(self) -> None:
        super().__init__()
        self._load_ui_font()
        self.application = Application()

        self.bridge = ReadingBridge()
        self.bridge.readings_received.connect(self._on_readings)
        self.bridge.status_received.connect(self._set_status)
        self.bridge.ble_devices_received.connect(self._choose_ble_device)
        self.bridge.ble_state_received.connect(self._on_ble_state)
        self.bridge.serial_state_received.connect(self._on_serial_state)
        self.bridge.dashboard_received.connect(self._resolve_dashboard_conflict)
        self.bridge.cloud_restore_received.connect(self._complete_cloud_restore)
        self.bridge.mongo_connection_received.connect(self._on_mongo_connection)
        self.bridge.mongo_test_received.connect(self._on_mongo_test)

        self.serial: SerialReceiver | None = None
        self.wifi: WiFiReceiver | None = None
        self.ble: BluetoothReceiver | None = None
        self.simulator = SimulationReceiver(
            self._publish_readings,
            status_callback=lambda msg: self.bridge.status_received.emit(msg),
        )
        self.mongodb = MongoDBClient()
        self.sync_manager = SyncManager(self.application.database)

        self._latest: list[SensorReading] = []
        self._sensor = ""
        self._device = ""
        self._active_dashboard: DashboardModel | None = None
        self._mongo_sync_mode = "Upload once"
        self._active_mpl_toolbar: NavigationToolbar2QT | None = None
        self._active_graph: GraphWidget | None = None

        self.setWindowTitle("IoT Dashboard Builder")
        self.resize(1460, 900)
        self.setStyleSheet(MAIN_STYLESHEET)

        # Central split: Left scrollable control builder | Right large workspace
        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = self._build_sidebar()
        root.addWidget(self.sidebar)

        workspace = QWidget()
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(14, 10, 14, 12)
        workspace_layout.setSpacing(10)

        # Top toolbar bar (echoing the screenshot's icon bar over the graph area)
        top_card = QFrame()
        top_card.setObjectName("topToolbarCard")
        top_card.setMinimumHeight(46)
        top_row = QHBoxLayout(top_card)
        top_row.setContentsMargins(10, 5, 10, 5)
        top_row.setSpacing(8)

        self.mpl_toolbar_slot = QHBoxLayout()
        self.mpl_toolbar_slot.setContentsMargins(0, 0, 0, 0)
        self.mpl_toolbar_hint = QLabel("Select a chart to enable Matplotlib pan / zoom / save")
        self.mpl_toolbar_hint.setStyleSheet("color: #64748b; font-size: 11px;")
        self.mpl_toolbar_slot.addWidget(self.mpl_toolbar_hint)
        top_row.addLayout(self.mpl_toolbar_slot)

        top_row.addStretch()

        name_lbl = QLabel("Dashboard:")
        name_lbl.setStyleSheet("color: #93c5fd; font-size: 11px; font-weight: 600;")
        top_row.addWidget(name_lbl)
        self.dashboard_name_edit = QLineEdit("Untitled dashboard")
        self.dashboard_name_edit.setFixedWidth(210)
        top_row.addWidget(self.dashboard_name_edit)

        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self._save_dashboard)
        load_btn = QPushButton("Open")
        load_btn.clicked.connect(self._load_dashboard)
        import_btn = QPushButton("Import")
        import_btn.clicked.connect(self._import_file)
        export_btn = QPushButton("Export CSV")
        export_btn.clicked.connect(self._export_csv)
        for btn in (save_btn, load_btn, import_btn, export_btn):
            top_row.addWidget(btn)

        workspace_layout.addWidget(top_card)

        # Main large dashboard builder canvas
        self.dashboard_canvas = DashboardCanvas()
        self.dashboard_canvas.frame_selected.connect(self._on_frame_selected)
        workspace_layout.addWidget(self.dashboard_canvas, 1)

        # Readout / telemetry summary strip right above the action buttons (matching reference)
        readout_box = QVBoxLayout()
        readout_box.setContentsMargins(2, 0, 2, 0)
        readout_box.setSpacing(2)
        self.readout_primary = QLabel("Samples received: 0   Detected keys: none   Charts: 0")
        self.readout_primary.setObjectName("readoutPrimary")
        self.readout_secondary = QLabel(
            "MongoDB: disconnected   Wi-Fi: stopped   Bluetooth: idle   Serial: idle   Simulation: stopped"
        )
        self.readout_secondary.setObjectName("readoutSecondary")
        readout_box.addWidget(self.readout_primary)
        readout_box.addWidget(self.readout_secondary)
        workspace_layout.addLayout(readout_box)

        # Bottom row of 3 wide rounded blue action buttons (matching reference UI)
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(10)

        self.paste_data_btn = QPushButton("Paste JSON / Python Dict")
        self.paste_data_btn.setObjectName("primaryAction")
        self.paste_data_btn.clicked.connect(self._open_paste_dialog)

        self.arrange_btn = QPushButton("Auto-Arrange Dashboard")
        self.arrange_btn.setObjectName("primaryAction")
        self.arrange_btn.clicked.connect(self.dashboard_canvas.auto_arrange)

        self.clear_canvas_btn = QPushButton("Clear Canvas")
        self.clear_canvas_btn.setObjectName("primaryAction")
        self.clear_canvas_btn.clicked.connect(self._confirm_clear_canvas)

        bottom_row.addWidget(self.paste_data_btn, 1)
        bottom_row.addWidget(self.arrange_btn, 1)
        bottom_row.addWidget(self.clear_canvas_btn, 1)
        workspace_layout.addLayout(bottom_row)

        root.addWidget(workspace, 1)
        self.setCentralWidget(central)

        self._build_menus()

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage(f"Ready · Local database: {self.application.database.path}")

        self.archive_timer = QTimer(self)
        self.archive_timer.setInterval(60 * 60 * 1000)
        self.archive_timer.timeout.connect(self._automatic_archive_check)
        self.archive_timer.start()

        self.mongo_auto_timer = QTimer(self)
        self.mongo_auto_timer.setInterval(30_000)
        self.mongo_auto_timer.timeout.connect(self._sync_mongodb)

        # Populate serial ports list once at startup
        self._refresh_serial_ports()

    def _make_help_button(self, topic: str, tooltip: str) -> QPushButton:
        btn = QPushButton("?")
        btn.setObjectName("helpButton")
        btn.setFixedSize(20, 20)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.clicked.connect(lambda _checked=False, t=topic: self._show_guide(t))
        return btn

    def _show_guide(self, topic: str) -> None:
        host = self.wifi_host_combo.currentData() if hasattr(self, "wifi_host_combo") else "0.0.0.0"
        port = self.wifi_port_spin.value() if hasattr(self, "wifi_port_spin") else 8765
        dialog = ConnectionGuideDialog(initial_tab=topic, wifi_port=port, wifi_host=host, parent=self)
        dialog.exec()

    def _group_header_row(self, caption: str, topic: str, tooltip: str) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 2)
        lbl = QLabel(caption)
        lbl.setStyleSheet("color: #94a3b8; font-size: 10px;")
        row.addWidget(lbl, 1)
        row.addWidget(self._make_help_button(topic, tooltip))
        return row

    def _build_sidebar(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setObjectName("sidebarScroll")
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(348)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        container = QFrame()
        container.setObjectName("sidebarContainer")
        container.setMaximumWidth(336)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 8, 10, 12)
        layout.setSpacing(9)

        # --- 1. MongoDB Connection Box ---
        mongo_box = QGroupBox("MongoDB")
        ml = QVBoxLayout(mongo_box)
        ml.setSpacing(6)
        ml.addLayout(
            self._group_header_row(
                "Connection URI (not Atlas API key)",
                "mongodb",
                "How to connect to MongoDB Atlas or local MongoDB",
            )
        )

        uri_row = QHBoxLayout()
        uri_row.setSpacing(4)
        self.mongo_uri_edit = QLineEdit()
        self.mongo_uri_edit.setEchoMode(QLineEdit.Password)
        self.mongo_uri_edit.setPlaceholderText("mongodb+srv://user:pass@cluster...")
        saved = load_uri("default")
        if saved:
            self.mongo_uri_edit.setText(saved)
        self.mongo_eye_btn = QPushButton("Show")
        self.mongo_eye_btn.setFixedWidth(48)
        self.mongo_eye_btn.setCheckable(True)
        self.mongo_eye_btn.toggled.connect(self._toggle_mongo_uri_visibility)
        uri_row.addWidget(self.mongo_uri_edit, 1)
        uri_row.addWidget(self.mongo_eye_btn)
        ml.addLayout(uri_row)

        db_row = QHBoxLayout()
        db_row.setSpacing(6)
        self.database_name_edit = QLineEdit("iot_dashboard")
        self.database_name_edit.setPlaceholderText("Database name")
        self.sync_mode_combo = QComboBox()
        self.sync_mode_combo.addItems(["Upload once", "Auto update"])
        self.sync_mode_combo.setCurrentText(self._mongo_sync_mode)
        self.sync_mode_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.sync_mode_combo.setMinimumContentsLength(8)
        db_row.addWidget(self.database_name_edit, 1)
        db_row.addWidget(self.sync_mode_combo, 1)
        ml.addLayout(db_row)

        mongo_btn_row = QHBoxLayout()
        mongo_btn_row.setSpacing(6)
        self.test_mongo_btn = QPushButton("Test")
        self.test_mongo_btn.clicked.connect(self._test_mongodb_from_sidebar)
        self.connect_button = QPushButton("Connect MongoDB")
        self.connect_button.setObjectName("miniConnect")
        self.connect_button.clicked.connect(self._connect_mongodb_from_sidebar)
        mongo_btn_row.addWidget(self.test_mongo_btn)
        mongo_btn_row.addWidget(self.connect_button, 1)
        ml.addLayout(mongo_btn_row)

        self.connection_status = QLabel("● Not connected")
        self.connection_status.setWordWrap(True)
        self.connection_status.setStyleSheet("color: #94a3b8; font-size: 11px;")
        ml.addWidget(self.connection_status)

        mongo_ops = QGridLayout()
        mongo_ops.setSpacing(5)
        pull_btn = QPushButton("Pull Data")
        pull_btn.clicked.connect(self._download_mongodb)
        sync_btn = QPushButton("Sync Data")
        sync_btn.clicked.connect(self._sync_mongodb)
        up_dash_btn = QPushButton("Upload UI")
        up_dash_btn.clicked.connect(self._upload_dashboard)
        up_json_btn = QPushButton("Upload JSON...")
        up_json_btn.setToolTip("Select a dashboard .json file to load and/or upload directly to MongoDB")
        up_json_btn.clicked.connect(self._upload_dashboard_json_file)
        mongo_ops.addWidget(pull_btn, 0, 0)
        mongo_ops.addWidget(sync_btn, 0, 1)
        mongo_ops.addWidget(up_dash_btn, 1, 0)
        mongo_ops.addWidget(up_json_btn, 1, 1)
        ml.addLayout(mongo_ops)
        layout.addWidget(mongo_box)

        # --- 2. Wi-Fi Connection Box ---
        wifi_box = QGroupBox("Wi-Fi (HTTP JSON)")
        wl = QVBoxLayout(wifi_box)
        wl.setSpacing(6)
        wl.addLayout(
            self._group_header_row(
                "Receive POST JSON / dicts from ESP32 or PC",
                "wifi",
                "How to send sensor data over Wi-Fi",
            )
        )
        wifi_cfg = QHBoxLayout()
        wifi_cfg.setSpacing(6)
        self.wifi_host_combo = QComboBox()
        self.wifi_host_combo.addItem("0.0.0.0 (LAN / ESP32)", "0.0.0.0")
        self.wifi_host_combo.addItem("127.0.0.1 (Local)", "127.0.0.1")
        self.wifi_host_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.wifi_host_combo.setMinimumContentsLength(8)
        self.wifi_port_spin = QSpinBox()
        self.wifi_port_spin.setRange(1024, 65535)
        self.wifi_port_spin.setValue(8765)
        self.wifi_port_spin.setButtonSymbols(QSpinBox.NoButtons)
        self.wifi_port_spin.setAlignment(Qt.AlignCenter)
        self.wifi_port_spin.setFixedWidth(64)
        wifi_cfg.addWidget(self.wifi_host_combo, 1)
        wifi_cfg.addWidget(self.wifi_port_spin)
        wl.addLayout(wifi_cfg)

        wifi_btn_row = QHBoxLayout()
        self.wifi_toggle_btn = QPushButton("Start Wi-Fi")
        self.wifi_toggle_btn.setObjectName("miniConnect")
        self.wifi_toggle_btn.setCheckable(True)
        self.wifi_toggle_btn.toggled.connect(self._toggle_wifi)
        copy_wifi_btn = QPushButton("Copy URL")
        copy_wifi_btn.clicked.connect(self._copy_wifi_endpoint)
        wifi_btn_row.addWidget(self.wifi_toggle_btn, 1)
        wifi_btn_row.addWidget(copy_wifi_btn)
        wl.addLayout(wifi_btn_row)

        self.wifi_status_label = QLabel(f"● Stopped · http://{get_local_ip()}:8765/api/readings")
        self.wifi_status_label.setWordWrap(True)
        self.wifi_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
        wl.addWidget(self.wifi_status_label)
        layout.addWidget(wifi_box)

        # --- 3. Bluetooth (BLE) Connection Box ---
        ble_box = QGroupBox("Bluetooth (BLE)")
        bl = QVBoxLayout(ble_box)
        bl.setSpacing(6)
        bl.addLayout(
            self._group_header_row(
                "Notify Characteristic UUID (ESP32 default filled)",
                "bluetooth",
                "How to connect Bluetooth Low Energy devices",
            )
        )
        self.ble_uuid_edit = QLineEdit(DEFAULT_CHARACTERISTIC_UUID)
        self.ble_uuid_edit.setPlaceholderText("Characteristic UUID")
        bl.addWidget(self.ble_uuid_edit)

        ble_btn_row = QHBoxLayout()
        self.ble_scan_btn = QPushButton("Scan && Connect")
        self.ble_scan_btn.setObjectName("miniConnect")
        self.ble_scan_btn.clicked.connect(self._connect_ble)
        self.ble_disconnect_btn = QPushButton("Stop")
        self.ble_disconnect_btn.setEnabled(False)
        self.ble_disconnect_btn.clicked.connect(self._disconnect_ble)
        ble_btn_row.addWidget(self.ble_scan_btn, 1)
        ble_btn_row.addWidget(self.ble_disconnect_btn)
        bl.addLayout(ble_btn_row)

        self.ble_status_label = QLabel("● Idle")
        self.ble_status_label.setWordWrap(True)
        self.ble_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
        bl.addWidget(self.ble_status_label)
        layout.addWidget(ble_box)

        # --- 4. USB Serial Connection Box ---
        serial_box = QGroupBox("USB Serial")
        sl = QVBoxLayout(serial_box)
        sl.setSpacing(6)
        sl.addLayout(
            self._group_header_row(
                "Newline-delimited JSON / dict over COM port",
                "serial",
                "How to connect USB Serial devices",
            )
        )
        port_row = QHBoxLayout()
        self.serial_port_combo = QComboBox()
        self.serial_port_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.serial_port_combo.setMinimumContentsLength(8)
        refresh_btn = QPushButton("↻")
        refresh_btn.setFixedWidth(30)
        refresh_btn.setToolTip("Refresh COM ports")
        refresh_btn.clicked.connect(self._refresh_serial_ports)
        port_row.addWidget(self.serial_port_combo, 1)
        port_row.addWidget(refresh_btn)
        sl.addLayout(port_row)

        serial_btn_row = QHBoxLayout()
        self.serial_baud_combo = QComboBox()
        self.serial_baud_combo.addItems(["9600", "57600", "115200", "230400", "921600"])
        self.serial_baud_combo.setCurrentText("115200")
        self.serial_baud_combo.setFixedWidth(78)
        self.serial_connect_btn = QPushButton("Connect")
        self.serial_connect_btn.setObjectName("miniConnect")
        self.serial_connect_btn.clicked.connect(self._toggle_serial_from_sidebar)
        serial_btn_row.addWidget(self.serial_baud_combo)
        serial_btn_row.addWidget(self.serial_connect_btn, 1)
        sl.addLayout(serial_btn_row)

        self.serial_status_label = QLabel("● Idle")
        self.serial_status_label.setWordWrap(True)
        self.serial_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
        sl.addWidget(self.serial_status_label)
        layout.addWidget(serial_box)

        # --- 4b. Data Simulation Box ---
        sim_box = QGroupBox("Simulation")
        sml = QVBoxLayout(sim_box)
        sml.setSpacing(6)
        sim_hint = QLabel("Generate synthetic multi-key JSON readings on demand")
        sim_hint.setStyleSheet("color: #94a3b8; font-size: 10px;")
        sml.addWidget(sim_hint)

        sim_cfg = QHBoxLayout()
        sim_cfg.setSpacing(6)
        self.sim_scenario_combo = QComboBox()
        self.sim_scenario_combo.addItems(list(SIM_SCENARIOS.keys()))
        self.sim_scenario_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.sim_scenario_combo.setMinimumContentsLength(8)
        self.sim_interval_spin = QDoubleSpinBox()
        self.sim_interval_spin.setRange(0.2, 10.0)
        self.sim_interval_spin.setSingleStep(0.2)
        self.sim_interval_spin.setValue(1.0)
        self.sim_interval_spin.setSuffix(" s")
        self.sim_interval_spin.setButtonSymbols(QSpinBox.NoButtons)
        self.sim_interval_spin.setAlignment(Qt.AlignCenter)
        self.sim_interval_spin.setFixedWidth(56)
        sim_cfg.addWidget(self.sim_scenario_combo, 1)
        sim_cfg.addWidget(self.sim_interval_spin)
        sml.addLayout(sim_cfg)

        self.sim_device_edit = QLineEdit("simulator-01")
        self.sim_device_edit.setPlaceholderText("Simulated device ID")
        sml.addWidget(self.sim_device_edit)

        sim_btn_row = QHBoxLayout()
        sim_btn_row.setSpacing(6)
        self.sim_toggle_btn = QPushButton("Start Simulation")
        self.sim_toggle_btn.setObjectName("miniConnect")
        self.sim_toggle_btn.setCheckable(True)
        self.sim_toggle_btn.toggled.connect(self._toggle_simulation)
        self.sim_burst_btn = QPushButton("+25 Burst")
        self.sim_burst_btn.setToolTip("Immediately inject 25 historical samples for testing histograms, pies & box plots")
        self.sim_burst_btn.clicked.connect(self._inject_sim_burst)
        sim_btn_row.addWidget(self.sim_toggle_btn, 1)
        sim_btn_row.addWidget(self.sim_burst_btn)
        sml.addLayout(sim_btn_row)

        self.sim_status_label = QLabel("● Stopped · Keys: temperature, humidity, pressure, voltage, light")
        self.sim_status_label.setWordWrap(True)
        self.sim_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
        sml.addWidget(self.sim_status_label)
        self.sim_scenario_combo.currentTextChanged.connect(self._update_sim_key_hint)
        layout.addWidget(sim_box)

        # --- 5. Charts & Graphs Builder Menu ---
        charts_box = QGroupBox("Charts && Graphs (Matplotlib)")
        cl = QVBoxLayout(charts_box)
        cl.setSpacing(6)
        cl.addLayout(
            self._group_header_row(
                "Click to add · select any JSON/dict key per chart",
                "data_keys",
                "How JSON / Python dictionary keys map to graphs",
            )
        )
        grid = QGridLayout()
        grid.setSpacing(6)
        for idx, (widget_type, label) in enumerate(self.graph_palette):
            btn = QPushButton(label)
            btn.setObjectName("chartBtn")
            btn.setIcon(chart_icon(widget_type, 20))
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, kind=widget_type: self._add_widget(kind))
            grid.addWidget(btn, idx // 2, idx % 2)
        cl.addLayout(grid)
        layout.addWidget(charts_box)

        # --- 6. KPI / Utility Widgets ---
        widgets_box = QGroupBox("Dashboard Widgets")
        wg = QGridLayout(widgets_box)
        wg.setSpacing(6)
        for idx, (widget_type, label) in enumerate([
            ("numeric_card", "Numeric Card"),
            ("gauge", "Gauge"),
            ("statistics", "Statistics"),
            ("alert", "Alert Panel"),
        ]):
            btn = QPushButton(f"+ {label}")
            btn.setObjectName("chartBtn")
            btn.clicked.connect(lambda _checked=False, kind=widget_type: self._add_widget(kind))
            wg.addWidget(btn, idx // 2, idx % 2)
        layout.addWidget(widgets_box)

        # Put a concise guide line inside bottom of sidebar as well
        layout.addStretch()
        scroll.setWidget(container)
        return scroll

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("File")
        for label, handler in [
            ("Paste JSON / Python Dictionary...", self._open_paste_dialog),
            ("Import readings JSON / CSV...", self._import_file),
            ("Export readings to CSV...", self._export_csv),
            ("Save Readings JSON...", self._save_readings_json),
            ("Save Dashboard...", self._save_dashboard),
            ("Load Dashboard JSON...", self._load_dashboard),
            ("Upload Dashboard JSON File...", self._upload_dashboard_json_file),
        ]:
            action = QAction(label, self)
            action.triggered.connect(handler)
            file_menu.addAction(action)

        tools_menu = self.menuBar().addMenu("Tools")
        for label, handler in [
            ("Configure MongoDB", self._configure_mongodb),
            ("Sync MongoDB Now", self._sync_mongodb),
            ("Download MongoDB Readings", self._download_mongodb),
            ("Upload Dashboard to MongoDB", self._upload_dashboard),
            ("Upload Dashboard JSON File to MongoDB...", self._upload_dashboard_json_file),
            ("Download Dashboard from MongoDB...", self._download_dashboard),
            ("Archive Selected Readings...", self._archive_readings),
        ]:
            action = QAction(label, self)
            action.triggered.connect(handler)
            tools_menu.addAction(action)

        dashboard_menu = self.menuBar().addMenu("Dashboard")
        for widget_type, label in self.graph_palette:
            action = QAction(f"Add {label}", self)
            action.triggered.connect(lambda _checked=False, kind=widget_type: self._add_widget(kind))
            dashboard_menu.addAction(action)

        help_menu = self.menuBar().addMenu("Help")
        guide_action = QAction("Connection & Data Guide (?)", self)
        guide_action.triggered.connect(lambda: self._show_guide("mongodb"))
        help_menu.addAction(guide_action)

    @staticmethod
    def _load_ui_font() -> None:
        app = QApplication.instance()
        if app is None:
            return
        font_directories = QStandardPaths.standardLocations(QStandardPaths.FontsLocation)
        for font_name in ("segoeui.ttf", "arial.ttf"):
            font_path = next(
                (Path(directory) / font_name for directory in font_directories
                 if (Path(directory) / font_name).is_file()),
                None,
            )
            if font_path is None:
                continue
            font_id = QFontDatabase.addApplicationFont(str(font_path))
            families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
            if families:
                app.setFont(QFont(families[0], 9))
                return

    def _toggle_mongo_uri_visibility(self, visible: bool) -> None:
        self.mongo_uri_edit.setEchoMode(QLineEdit.Normal if visible else QLineEdit.Password)
        self.mongo_eye_btn.setText("Hide" if visible else "Show")

    def _copy_wifi_endpoint(self) -> None:
        host = self.wifi_host_combo.currentData()
        ip = get_local_ip() if host == "0.0.0.0" else host
        url = f"http://{ip}:{self.wifi_port_spin.value()}/api/readings"
        QApplication.clipboard().setText(url)
        self.status.showMessage(f"Copied Wi-Fi endpoint: {url}")

    def _refresh_serial_ports(self) -> None:
        import serial.tools.list_ports

        self.serial_port_combo.clear()
        ports = list(serial.tools.list_ports.comports())
        if not ports:
            self.serial_port_combo.addItem("No ports found", "")
            return
        for port in ports:
            self.serial_port_combo.addItem(f"{port.device} — {port.description}", port.device)

    @Slot(object)
    def _on_frame_selected(self, frame: DashboardFrame | None) -> None:
        if self._active_mpl_toolbar is not None:
            _remove_mpl_toolbar(self._active_mpl_toolbar, self.mpl_toolbar_slot)
            self._active_mpl_toolbar = None
        self._active_graph = None

        graph: GraphWidget | None = None
        if frame is not None and frame.layout() and frame.layout().count():
            child = frame.layout().itemAt(0).widget()
            if isinstance(child, GraphWidget):
                graph = child

        if graph is not None:
            self.mpl_toolbar_hint.hide()
            toolbar = NavigationToolbar2QT(graph.canvas, self)
            toolbar.setFixedHeight(34)
            toolbar.setIconSize(QSize(18, 18))
            for action in toolbar.actions():
                icon = action.icon()
                if not icon.isNull():
                    pm = icon.pixmap(24, 24)
                    tinted = QPixmap(pm.size())
                    tinted.fill(Qt.transparent)
                    p = QPainter(tinted)
                    p.drawPixmap(0, 0, pm)
                    p.setCompositionMode(QPainter.CompositionMode_SourceIn)
                    p.fillRect(tinted.rect(), QColor("#f1f5f9"))
                    p.end()
                    action.setIcon(QIcon(tinted))
            toolbar.setStyleSheet(
                "QToolBar { background: transparent; border: none; spacing: 3px; padding: 0px; } "
                "QToolButton { background: #18253d; border: 1px solid #2b4166; border-radius: 5px; padding: 3px; } "
                "QToolButton:hover { border-color: #38bdf8; background: #223557; } "
                "QToolButton:checked { background: #0275b8; border-color: #5fd3e6; }"
            )
            self.mpl_toolbar_slot.addWidget(toolbar)
            self._active_mpl_toolbar = toolbar
            self._active_graph = graph
        else:
            self.mpl_toolbar_hint.show()
        self._update_readouts()

    def _update_readouts(self) -> None:
        keys = sorted({r.sensor for r in self._latest if r.sensor})
        keys_preview = ", ".join(keys[:6]) + (f" (+{len(keys) - 6} more)" if len(keys) > 6 else "")
        if not keys_preview:
            keys_preview = "none"
        count_widgets = len(self.dashboard_canvas.active_frames())
        if self._active_graph is not None:
            self.readout_primary.setText(
                f"{self._active_graph.last_stats_text}   |   Keys: {keys_preview}   |   Widgets: {count_widgets}"
            )
        else:
            self.readout_primary.setText(
                f"Samples received: {len(self._latest)}   |   Detected keys: {keys_preview}   |   Widgets: {count_widgets}"
            )

        mongo_state = f"connected ({self.mongodb.database_name})" if self.mongodb.is_connected() else "disconnected"
        wifi_state = f"listening ({self.wifi.endpoint_url()})" if (self.wifi and self.wifi.running) else "stopped"
        ble_state = "connected" if (self.ble and self.ble.connected) else "idle"
        serial_state = "connected" if (self.serial and self.serial.connected) else "idle"
        sim_state = f"running ({self.simulator.scenario})" if self.simulator.running else "stopped"
        self.readout_secondary.setText(
            f"MongoDB: {mongo_state}   ·   Wi-Fi: {wifi_state}   ·   Bluetooth: {ble_state}   ·   Serial: {serial_state}   ·   Simulation: {sim_state}"
        )

    def _publish_readings(self, readings: list[SensorReading]) -> None:
        self.bridge.readings_received.emit(readings)

    @Slot(list)
    def _on_readings(self, readings: list[SensorReading]) -> None:
        if not readings:
            return
        inserted = self.application.database.insert_readings(readings)
        for reading in readings:
            self.application.database.register_device(
                reading.device_id,
                reading.source,
                metadata=reading.metadata,
            )
        self.application.buffer.append(readings)
        self.application.events.publish(
            "reading.accepted",
            {"readings": [r.model_dump(mode="json") for r in readings]},
        )
        self._latest.extend(readings)
        if len(self._latest) > 50_000:
            self._latest = self._latest[-50_000:]
        self._refresh_all_widgets()
        self.status.showMessage(f"Received {len(readings)} readings ({inserted} stored)")

    def _refresh_all_widgets(self) -> None:
        for frame in self.dashboard_canvas.active_frames():
            layout = frame.layout()
            if layout is None or layout.count() == 0:
                continue
            child = layout.itemAt(0).widget()
            if hasattr(child, "update_readings"):
                child.update_readings(self._latest)
        self._update_readouts()

    @Slot(str)
    def _set_status(self, message: str) -> None:
        self.status.showMessage(message)
        self._update_readouts()

    def _open_paste_dialog(self) -> None:
        dialog = PasteDataDialog(self)
        if dialog.exec() == dialog.Accepted and dialog.parsed_readings:
            self._publish_readings(dialog.parsed_readings)

    def _confirm_clear_canvas(self) -> None:
        if not self.dashboard_canvas.active_frames():
            return
        answer = QMessageBox.question(
            self,
            "Clear Canvas",
            "Remove all charts and widgets from the dashboard canvas?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.dashboard_canvas.clear()
            self._on_frame_selected(None)
            self.status.showMessage("Dashboard canvas cleared")

    def _update_sim_key_hint(self, scenario: str) -> None:
        if self.simulator.running:
            return
        keys = ", ".join(k for k, _ in SIM_SCENARIOS.get(scenario, []))
        self.sim_status_label.setText(f"● Stopped · Keys: {keys}")
        self.sim_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")

    def _toggle_simulation(self, checked: bool) -> None:
        if checked:
            scenario = self.sim_scenario_combo.currentText()
            interval = float(self.sim_interval_spin.value())
            device_id = self.sim_device_edit.text().strip() or "simulator-01"
            self.simulator.start(interval_seconds=interval, scenario=scenario, device_id=device_id)
            self.sim_toggle_btn.setText("Stop Simulation")
            keys = ", ".join(k for k, _ in SIM_SCENARIOS.get(scenario, []))
            self.sim_status_label.setText(f"● Running ({scenario}, {interval:g}s) · Keys: {keys}")
            self.sim_status_label.setStyleSheet("color: #4ade80; font-size: 10px;")
            self.sim_scenario_combo.setEnabled(False)
            self.sim_interval_spin.setEnabled(False)
            self.sim_device_edit.setEnabled(False)
        else:
            self.simulator.stop()
            self.sim_toggle_btn.setText("Start Simulation")
            self.sim_scenario_combo.setEnabled(True)
            self.sim_interval_spin.setEnabled(True)
            self.sim_device_edit.setEnabled(True)
            self._update_sim_key_hint(self.sim_scenario_combo.currentText())
        self._update_readouts()

    def _inject_sim_burst(self) -> None:
        scenario = self.sim_scenario_combo.currentText()
        device_id = self.sim_device_edit.text().strip() or "simulator-01"
        readings = generate_burst(count=25, scenario=scenario, device_id=device_id)
        self._publish_readings(readings)
        self.status.showMessage(f"Injected 25 simulated '{scenario}' ticks ({len(readings)} readings)")

    # --- Wi-Fi ---
    def _toggle_wifi(self, checked: bool) -> None:
        if checked:
            host = self.wifi_host_combo.currentData()
            port = self.wifi_port_spin.value()
            self.wifi = WiFiReceiver(
                self._publish_readings,
                host=host,
                port=port,
                status_callback=lambda msg: self.bridge.status_received.emit(msg),
            )
            ok = self.wifi.start()
            if ok:
                url = self.wifi.endpoint_url()
                self.wifi_toggle_btn.setText("Stop Wi-Fi")
                self.wifi_status_label.setText(f"● Listening · {url}")
                self.wifi_status_label.setStyleSheet("color: #4ade80; font-size: 10px;")
                self.wifi_host_combo.setEnabled(False)
                self.wifi_port_spin.setEnabled(False)
            else:
                err = self.wifi.last_error or "Could not start Wi-Fi server"
                self.wifi = None
                self.wifi_toggle_btn.blockSignals(True)
                self.wifi_toggle_btn.setChecked(False)
                self.wifi_toggle_btn.blockSignals(False)
                self.wifi_toggle_btn.setText("Start Wi-Fi")
                self.wifi_status_label.setText(f"● Error · {err}")
                self.wifi_status_label.setStyleSheet("color: #f87171; font-size: 10px;")
        else:
            if self.wifi:
                self.wifi.stop()
                self.wifi = None
            self.wifi_toggle_btn.setText("Start Wi-Fi")
            ip = get_local_ip()
            self.wifi_status_label.setText(f"● Stopped · http://{ip}:{self.wifi_port_spin.value()}/api/readings")
            self.wifi_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
            self.wifi_host_combo.setEnabled(True)
            self.wifi_port_spin.setEnabled(True)
        self._update_readouts()

    # --- Bluetooth (BLE) ---
    def _connect_ble(self) -> None:
        characteristic = self.ble_uuid_edit.text().strip()
        if not characteristic:
            QMessageBox.warning(self, "Bluetooth", "Enter a BLE Characteristic UUID (click '?' for the guide).")
            return
        self.ble_scan_btn.setEnabled(False)
        self.ble_status_label.setText("● Scanning BLE devices (5s)...")
        self.ble_status_label.setStyleSheet("color: #fbbf24; font-size: 10px;")

        def discover() -> None:
            try:
                import asyncio

                devices = asyncio.run(BleakScanner.discover(timeout=5.0))
                choices = [
                    f"{device.address} - {device.name or 'Unknown device'}"
                    for device in devices
                ]
                if not choices:
                    self.bridge.ble_state_received.emit(False, "No Bluetooth LE devices found nearby")
                    return
                self.bridge.ble_devices_received.emit(choices)
            except Exception as exc:
                self.bridge.ble_state_received.emit(False, f"BLE scan failed: {exc}")

        Thread(target=discover, daemon=True).start()

    @Slot(list)
    def _choose_ble_device(self, choices: list[str]) -> None:
        self.ble_scan_btn.setEnabled(True)
        choice, accepted = QInputDialog.getItem(
            self,
            "Bluetooth Device",
            "Choose a BLE device:",
            choices,
            0,
            False,
        )
        if not accepted:
            self.ble_status_label.setText("● Scan cancelled")
            self.ble_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
            return
        address = choice.split(" - ", 1)[0]
        self.ble = BluetoothReceiver(
            self._publish_readings,
            characteristic_uuid=self.ble_uuid_edit.text().strip(),
            status_callback=lambda msg: self.bridge.status_received.emit(msg),
            state_callback=lambda ok, msg: self.bridge.ble_state_received.emit(ok, msg),
        )
        self.ble.start(address)
        self.ble_disconnect_btn.setEnabled(True)
        self.ble_status_label.setText(f"● Connecting to {address}...")
        self.ble_status_label.setStyleSheet("color: #fbbf24; font-size: 10px;")

    @Slot(bool, str)
    def _on_ble_state(self, connected: bool, message: str) -> None:
        self.ble_scan_btn.setEnabled(True)
        self.ble_disconnect_btn.setEnabled(connected)
        self.ble_status_label.setText(f"● {message}")
        self.ble_status_label.setStyleSheet(
            "color: #4ade80; font-size: 10px;" if connected else "color: #f87171; font-size: 10px;"
        )
        self.status.showMessage(message)
        self._update_readouts()

    def _disconnect_ble(self) -> None:
        if self.ble:
            self.ble.stop()
            self.ble = None
        self.ble_disconnect_btn.setEnabled(False)
        self.ble_status_label.setText("● Idle")
        self.ble_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
        self._update_readouts()

    # --- USB Serial ---
    def _toggle_serial_from_sidebar(self) -> None:
        if self.serial and self.serial.connected:
            self.serial.stop()
            self.serial = None
            self.serial_connect_btn.setText("Connect")
            self.serial_status_label.setText("● Disconnected")
            self.serial_status_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
            self._update_readouts()
            return
        port = self.serial_port_combo.currentData()
        if not port:
            QMessageBox.warning(self, "Serial Connection", "No serial port selected. Plug in a device and click ↻.")
            return
        baud = int(self.serial_baud_combo.currentText())
        self.serial = SerialReceiver(
            self._publish_readings,
            status_callback=lambda msg: self.bridge.status_received.emit(msg),
            state_callback=lambda ok, msg: self.bridge.serial_state_received.emit(ok, msg),
        )
        self.serial.start(port, baud=baud)
        self.serial_status_label.setText(f"● Connecting to {port}...")
        self.serial_status_label.setStyleSheet("color: #fbbf24; font-size: 10px;")

    @Slot(bool, str)
    def _on_serial_state(self, connected: bool, message: str) -> None:
        self.serial_connect_btn.setText("Disconnect" if connected else "Connect")
        self.serial_status_label.setText(f"● {message}")
        self.serial_status_label.setStyleSheet(
            "color: #4ade80; font-size: 10px;" if connected else "color: #f87171; font-size: 10px;"
        )
        self.status.showMessage(message)
        self._update_readouts()

    # --- MongoDB ---
    def _configure_mongodb(self) -> None:
        self.mongo_uri_edit.setFocus()
        self.status.showMessage("Enter your MongoDB connection URI in the top-left panel")

    def _test_mongodb_from_sidebar(self) -> None:
        uri = self.mongo_uri_edit.text().strip()
        db_name = self.database_name_edit.text().strip()
        self.test_mongo_btn.setEnabled(False)
        self.connection_status.setText("● Testing connection...")
        self.connection_status.setStyleSheet("color: #fbbf24; font-size: 11px;")

        def worker() -> None:
            ok, msg, _cols = self.mongodb.test_connection(uri, db_name)
            self.bridge.mongo_test_received.emit(ok, msg)

        Thread(target=worker, daemon=True).start()

    @Slot(bool, str)
    def _on_mongo_test(self, ok: bool, message: str) -> None:
        self.test_mongo_btn.setEnabled(True)
        self.connection_status.setText(f"● {message}")
        self.connection_status.setStyleSheet(
            "color: #4ade80; font-size: 11px;" if ok else "color: #f87171; font-size: 11px;"
        )
        self.status.showMessage(message)

    def _connect_mongodb_from_sidebar(self) -> None:
        uri = self.mongo_uri_edit.text().strip()
        database_name = self.database_name_edit.text().strip()
        if not uri or not database_name:
            QMessageBox.warning(
                self,
                "MongoDB Connection",
                "Enter a MongoDB connection URI and database name (click '?' for help).",
            )
            return
        self._mongo_sync_mode = self.sync_mode_combo.currentText()
        self.connect_button.setEnabled(False)
        self.connection_status.setText("● Connecting...")
        self.connection_status.setStyleSheet("color: #fbbf24; font-size: 11px;")

        def worker() -> None:
            try:
                self.mongodb.connect(uri, database_name)
                saved = save_uri("default", uri)
                suffix = "" if saved else " (keyring unavailable; not remembered)"
                self.bridge.mongo_connection_received.emit(True, f"{database_name}{suffix}")
            except Exception as exc:
                self.bridge.mongo_connection_received.emit(False, describe_mongo_error(exc))

        Thread(target=worker, daemon=True).start()

    @Slot(bool, str)
    def _on_mongo_connection(self, connected: bool, message: str) -> None:
        self.connect_button.setEnabled(True)
        if not connected:
            self.connection_status.setText(f"● {message}")
            self.connection_status.setStyleSheet("color: #f87171; font-size: 11px;")
            self.status.showMessage(f"MongoDB: {message}")
            self._update_readouts()
            return
        self.connection_status.setText(f"● Connected · {message}")
        self.connection_status.setStyleSheet("color: #4ade80; font-size: 11px;")
        self.status.showMessage(f"MongoDB connected: {message}")
        if self._mongo_sync_mode == "Auto update":
            self.mongo_auto_timer.start()
        else:
            self.mongo_auto_timer.stop()
        self._update_readouts()
        answer = QMessageBox.question(
            self,
            "Pull Existing MongoDB Data?",
            "Connection established. Pull saved readings and dashboards now?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if answer == QMessageBox.Yes:
            self._restore_cloud_data()

    def _restore_cloud_data(self) -> None:
        if self.mongodb.database is None:
            return

        def worker() -> None:
            try:
                readings = download_readings(self.mongodb.database)
                rows = list(
                    self.mongodb.database["dashboards"].find(
                        {},
                        {"_id": 0, "dashboard_id": 1, "name": 1},
                    ).limit(100)
                )
                self.bridge.cloud_restore_received.emit(readings, rows)
            except Exception as exc:
                self.bridge.status_received.emit(f"MongoDB pull failed: {describe_mongo_error(exc)}")

        Thread(target=worker, daemon=True).start()

    @Slot(object, object)
    def _complete_cloud_restore(self, readings: list[SensorReading], dashboards: list[dict]) -> None:
        if readings:
            self._publish_readings(readings)
        if not dashboards:
            self.status.showMessage(f"Pulled {len(readings)} readings; no saved dashboards found")
            return
        choices = [
            f"{row.get('name') or 'Untitled'} ({row.get('dashboard_id', '')})"
            for row in dashboards
        ]
        choice, accepted = QInputDialog.getItem(
            self,
            "Restore Dashboard",
            "Choose a saved dashboard to open:",
            choices,
            0,
            False,
        )
        if accepted:
            dashboard_id = choice.rsplit("(", 1)[-1].rstrip(")")
            self._fetch_cloud_dashboard(dashboard_id)

    def _fetch_cloud_dashboard(self, dashboard_id: str) -> None:
        if self.mongodb.database is None:
            return

        def worker() -> None:
            try:
                dashboard = download_dashboard(self.mongodb.database, dashboard_id)
                if dashboard is None:
                    self.bridge.status_received.emit("Dashboard not found in MongoDB")
                    return
                self.bridge.dashboard_received.emit(dashboard)
            except Exception as exc:
                self.bridge.status_received.emit(f"Could not load dashboard: {describe_mongo_error(exc)}")

        Thread(target=worker, daemon=True).start()

    def _sync_mongodb(self) -> None:
        if self.mongodb.database is None:
            QMessageBox.warning(self, "MongoDB", "Connect MongoDB before synchronizing.")
            return

        def worker() -> None:
            try:
                pending = self.sync_manager.pending_readings()
                count = upsert_readings(self.mongodb.database, pending)
                self.sync_manager.mark_synced(pending)
                if self._active_dashboard is not None:
                    upsert_dashboard(self.mongodb.database, self._active_dashboard)
                self.bridge.status_received.emit(f"MongoDB sync complete: {count} readings")
            except Exception as exc:
                self.bridge.status_received.emit(f"MongoDB sync failed: {describe_mongo_error(exc)}")

        Thread(target=worker, daemon=True).start()

    def _download_mongodb(self) -> None:
        if self.mongodb.database is None:
            QMessageBox.warning(self, "MongoDB", "Connect MongoDB before downloading.")
            return

        def worker() -> None:
            try:
                readings = download_readings(self.mongodb.database)
                inserted = self.application.database.insert_readings(readings)
                self._publish_readings(readings)
                self.bridge.status_received.emit(f"Downloaded {len(readings)} readings ({inserted} new)")
            except Exception as exc:
                self.bridge.status_received.emit(f"MongoDB download failed: {describe_mongo_error(exc)}")

        Thread(target=worker, daemon=True).start()

    def _upload_dashboard(self) -> None:
        if self.mongodb.database is None:
            QMessageBox.warning(self, "MongoDB", "Connect MongoDB before uploading.")
            return
        if self._active_dashboard is None:
            choice = QMessageBox.question(
                self,
                "Save Dashboard",
                "Save this dashboard locally before uploading to MongoDB?",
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
                self.bridge.status_received.emit(f"Dashboard upload failed: {describe_mongo_error(exc)}")

        Thread(target=worker, daemon=True).start()

    def _upload_dashboard_json_file(self) -> None:
        """Pick a dashboard .json file from disk, load it onto the canvas, and upload to MongoDB if connected."""
        default_dir = Path(__file__).resolve().parents[2] / "dashboards"
        if not default_dir.is_dir():
            default_dir = config.data_directory() / "dashboards"
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Upload Dashboard JSON",
            str(default_dir),
            "Dashboard JSON (*.json)",
        )
        if not path:
            return
        try:
            dashboard = load_dashboard(Path(path))
        except Exception as exc:
            QMessageBox.critical(self, "Invalid Dashboard JSON", f"Could not read dashboard file:\n{exc}")
            return

        self._restore_dashboard_model(dashboard)

        if self.mongodb.database is None:
            QMessageBox.information(
                self,
                "Dashboard Loaded Locally",
                f"Loaded '{dashboard.name}' ({len(dashboard.widgets)} widgets) onto the canvas.\n\n"
                "Connect to MongoDB in the top-left panel to also upload it to the cloud.",
            )
            return

        def worker() -> None:
            try:
                upsert_dashboard(self.mongodb.database, dashboard)
                self.bridge.status_received.emit(
                    f"Uploaded dashboard JSON '{dashboard.name}' ({len(dashboard.widgets)} widgets) to MongoDB"
                )
            except Exception as exc:
                self.bridge.status_received.emit(
                    f"Dashboard JSON upload failed: {describe_mongo_error(exc)}"
                )

        Thread(target=worker, daemon=True).start()

    def _download_dashboard(self) -> None:
        if self.mongodb.database is None:
            QMessageBox.warning(self, "MongoDB", "Connect MongoDB before downloading.")
            return
        dashboard_id, accepted = QInputDialog.getText(
            self,
            "Cloud Dashboard",
            "Dashboard ID:",
            text=self._active_dashboard.dashboard_id if self._active_dashboard else "",
        )
        if not accepted or not dashboard_id.strip():
            return
        self._fetch_cloud_dashboard(dashboard_id.strip())

    @Slot(object)
    def _resolve_dashboard_conflict(self, cloud: DashboardModel) -> None:
        if self._active_dashboard is None or self._active_dashboard.updated_at == cloud.updated_at:
            self._restore_dashboard_model(cloud)
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("Dashboard Conflict")
        box.setText("Local and cloud dashboards have different update times. Choose which to keep.")
        box.addButton("Keep Local", QMessageBox.AcceptRole)
        cloud_button = box.addButton("Use Cloud", QMessageBox.DestructiveRole)
        cancel_button = box.addButton("Cancel", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is cloud_button:
            self._restore_dashboard_model(cloud)
        elif box.clickedButton() is cancel_button:
            self.status.showMessage("Dashboard conflict cancelled")

    def _restore_dashboard_model(self, dashboard: DashboardModel) -> None:
        self.dashboard_canvas.clear()
        for model in dashboard.widgets:
            widget = create_widget(model)
            source = model.data_sources[0] if model.data_sources else {}
            if isinstance(widget, GraphWidget):
                widget.configure({
                    "title": model.title,
                    "chart_type": model.widget_type,
                    "device_id": source.get("device_id", ""),
                    "sensor": source.get("sensor", ""),
                    "x_axis": model.axes.get("x_field", "timestamp"),
                    "y_axis": model.axes.get("y_field", "value"),
                    "bins": int(model.display.get("bins", 0) or 0),
                    **model.analysis,
                })
                widget.time_range = model.time_range
                widget.selected.connect(self._select_graph_frame)
                widget.settings_changed.connect(self._update_readouts)
            elif hasattr(widget, "data_key"):
                widget.data_key = source.get("sensor", "")
            self.dashboard_canvas.add_widget(widget)
            restore_geometry(self.dashboard_canvas.frames[-1], model.geometry)
        self._active_dashboard = dashboard
        self.dashboard_name_edit.setText(dashboard.name)
        self._refresh_all_widgets()
        self.status.showMessage(f"Loaded dashboard: {dashboard.name}")

    def _select_graph_frame(self, graph: GraphWidget) -> None:
        parent = graph.parentWidget()
        if isinstance(parent, DashboardFrame):
            self.dashboard_canvas.select_frame(parent)

    # --- Dashboard Widgets & Files ---
    def _add_widget(self, widget_type: str) -> None:
        title = dict(self.graph_palette).get(
            widget_type,
            widget_type.replace("_", " ").title(),
        )
        model = WidgetModel(
            widget_id=str(uuid4()),
            widget_type=widget_type,
            title=title,
            data_sources=[{"device_id": self._device, "sensor": self._sensor}],
        )
        widget = create_widget(model)
        if isinstance(widget, GraphWidget):
            widget.configure({
                "title": title,
                "chart_type": widget_type,
                "device_id": "",
                "sensor": "",
                "x_axis": "timestamp",
                "y_axis": "value",
            })
            widget.selected.connect(lambda g: self._select_graph_frame(g))
            widget.settings_changed.connect(self._update_readouts)
            widget.update_readings(self._latest)
        elif hasattr(widget, "update_readings"):
            widget.update_readings(self._latest)
        self.dashboard_canvas.add_widget(widget)
        self._update_readouts()
        self.status.showMessage(f"Added {model.title}")

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "readings.csv", "CSV Files (*.csv)")
        if not path:
            return
        count = export_readings_csv(Path(path), self._latest)
        self.status.showMessage(f"Exported {count} readings")

    def _save_readings_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save Readings JSON", "readings.json", "JSON Files (*.json)")
        if not path:
            return
        document = {
            "schema_version": 1,
            "device_id": self._device,
            "readings": [reading.model_dump(mode="json") for reading in self._latest],
        }
        Path(path).write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")
        self.status.showMessage(f"Saved {len(self._latest)} readings to {path}")

    def _import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Readings",
            "",
            "Reading Files (*.json *.txt *.csv)",
        )
        if not path:
            return
        imported: list[SensorReading] = []
        rejected = 0
        file_path = Path(path)
        try:
            if file_path.suffix.lower() in {".json", ".txt"}:
                raw_text = file_path.read_text(encoding="utf-8")
                payload = parse_payload_text(raw_text)
                imported = normalize_message(
                    payload,
                    "import",
                    allow_default_device=True,
                    default_device_id=file_path.stem,
                    allow_flat_dict=True,
                )
            else:
                import csv

                with file_path.open("r", newline="", encoding="utf-8-sig") as handle:
                    for row in csv.DictReader(handle):
                        try:
                            imported.extend(
                                normalize_message(
                                    {
                                        "device_id": row.get("device_id") or row.get("device") or file_path.stem,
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

    def _save_dashboard(self) -> None:
        default_dir = config.data_directory() / "dashboards"
        default_dir.mkdir(parents=True, exist_ok=True)
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Dashboard",
            str(default_dir / f"{self.dashboard_name_edit.text() or 'dashboard'}.json"),
            "Dashboard JSON (*.json)",
        )
        if not path:
            return
        now = datetime.now(timezone.utc)
        dashboard_id = self._active_dashboard.dashboard_id if self._active_dashboard else str(uuid4())
        created_at = self._active_dashboard.created_at if self._active_dashboard else now
        canvas_widgets = []
        for index, frame in enumerate(self.dashboard_canvas.active_frames()):
            child = frame.layout().itemAt(0).widget()
            title = getattr(child, "title_label", None)
            title_text = title.text() if title is not None else f"Widget {index + 1}"
            data_sources = [{"device_id": "", "sensor": getattr(child, "data_key", "")}]
            axes: dict = {}
            time_range = {"mode": "live", "start": None, "end": None}
            analysis: dict = {}
            display: dict = {}
            if isinstance(child, GraphWidget):
                settings = child.settings
                widget_type = child.graph_type
                data_sources = [{
                    "device_id": settings.get("device_id", ""),
                    "sensor": settings.get("sensor", ""),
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
                display = {"bins": int(settings.get("bins", 0) or 0)}
            else:
                widget_type = str(child.property("widget_type") or "widget")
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
            name=self.dashboard_name_edit.text().strip() or Path(path).stem,
            created_at=created_at,
            updated_at=now,
            widgets=canvas_widgets,
        )
        save_dashboard(Path(path), dashboard)
        self._active_dashboard = dashboard
        self.dashboard_name_edit.setText(dashboard.name)
        self.status.showMessage(f"Dashboard saved: {path}")

    def _load_dashboard(self) -> None:
        default_dir = config.data_directory() / "dashboards"
        default_dir.mkdir(parents=True, exist_ok=True)
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Dashboard",
            str(default_dir),
            "Dashboard JSON (*.json)",
        )
        if not path:
            return
        try:
            dashboard = load_dashboard(Path(path))
            self._restore_dashboard_model(dashboard)
        except Exception as exc:
            QMessageBox.critical(self, "Load Failed", str(exc))

    def _archive_readings(self) -> None:
        if not self._latest:
            QMessageBox.information(self, "Archive", "No readings are available to archive.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Archive Readings",
            str(config.data_directory() / "archives" / "readings-archive.csv"),
            "CSV Files (*.csv)",
        )
        if not path:
            return
        count = archive_readings(Path(path), self._latest)
        self.application.database.record_archive(Path(path), count)
        self.status.showMessage(f"Verified archive with {count} readings")

    def _automatic_archive_check(self) -> None:
        if len(self._latest) < 100_000:
            return
        archive_dir = config.data_directory() / "archives"
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        path = archive_dir / f"automatic-{timestamp}.csv"
        count = archive_readings(path, self._latest)
        self.application.database.record_archive(path, count)

    def closeEvent(self, event) -> None:
        self.simulator.stop()
        if self.serial:
            self.serial.stop()
        if self.ble:
            self.ble.stop()
        if self.wifi:
            self.wifi.stop()
        self.mongodb.close()
        self.application.shutdown()
        super().closeEvent(event)
