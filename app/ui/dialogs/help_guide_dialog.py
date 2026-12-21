"""Question-mark help guide dialog for MongoDB, Wi-Fi, Bluetooth, Serial, and JSON/dict keys."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.data_acquisition.bluetooth_receiver import (
    DEFAULT_CHARACTERISTIC_UUID,
    DEFAULT_SERVICE_UUID,
)
from app.data_acquisition.wifi_receiver import get_local_ip


_GUIDE_CSS = """
body { color: #e2e8f0; font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; line-height: 1.5; }
h2 { color: #5fd3e6; margin-top: 8px; margin-bottom: 6px; font-size: 15px; }
h3 { color: #93c5fd; margin-top: 12px; margin-bottom: 4px; font-size: 13px; }
code, pre {
    background-color: #090e1a;
    color: #7dd3fc;
    font-family: Consolas, 'Courier New', monospace;
    font-size: 12px;
}
pre {
    padding: 8px 10px;
    border: 1px solid #243247;
    border-radius: 6px;
}
.warn {
    background-color: #1f1b13;
    border-left: 3px solid #f59e0b;
    padding: 8px 10px;
    margin: 8px 0;
    color: #fde68a;
}
ul, ol { margin-top: 4px; margin-bottom: 8px; padding-left: 20px; }
li { margin-bottom: 3px; }
"""


def _wrap_html(body: str) -> str:
    return f"<html><head><style>{_GUIDE_CSS}</style></head><body>{body}</body></html>"


class ConnectionGuideDialog(QDialog):
    """Tabbed dark-themed guide opened by any '?' button in the builder sidebar."""

    TAB_KEYS = ["mongodb", "wifi", "bluetooth", "serial", "data_keys"]

    def __init__(
        self,
        initial_tab: str = "mongodb",
        wifi_port: int = 8765,
        wifi_host: str = "0.0.0.0",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Connection & Data Guide")
        self.resize(700, 560)
        self.setStyleSheet(
            """
            QDialog { background: #0d1321; color: #e2e8f0; }
            QTabWidget::pane {
                border: 1px solid #243247;
                background: #10192b;
                border-radius: 6px;
            }
            QTabBar::tab {
                background: #0f172a;
                color: #94a3b8;
                border: 1px solid #243247;
                padding: 8px 14px;
                margin-right: 4px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background: #0284c7;
                color: #f8fafc;
                font-weight: 600;
            }
            QTextBrowser {
                background: #10192b;
                border: none;
                padding: 10px;
                color: #e2e8f0;
            }
            QPushButton {
                background: #0284c7;
                color: #f8fafc;
                border: none;
                border-radius: 6px;
                padding: 8px 18px;
                font-weight: 600;
            }
            QPushButton:hover { background: #0369a1; }
            QPushButton#secondaryBtn {
                background: #1e293b;
                border: 1px solid #334155;
            }
            QPushButton#secondaryBtn:hover { border-color: #38bdf8; }
            """
        )

        lan_ip = get_local_ip()
        display_ip = lan_ip if wifi_host == "0.0.0.0" else wifi_host
        self._wifi_url = f"http://{display_ip}:{wifi_port}/api/readings"
        self._health_url = f"http://{display_ip}:{wifi_port}/health"

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        header = QLabel("How to Connect Data Sources & Select Graph Keys")
        header.setStyleSheet("font-size: 16px; font-weight: 700; color: #f8fafc;")
        root.addWidget(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._browser(self._mongodb_html()), "MongoDB")
        self.tabs.addTab(self._browser(self._wifi_html(display_ip, wifi_port)), "Wi-Fi (HTTP)")
        self.tabs.addTab(self._browser(self._bluetooth_html()), "Bluetooth (BLE)")
        self.tabs.addTab(self._browser(self._serial_html()), "USB Serial")
        self.tabs.addTab(self._browser(self._data_keys_html()), "JSON / Dict Keys")
        root.addWidget(self.tabs, 1)

        if initial_tab in self.TAB_KEYS:
            self.tabs.setCurrentIndex(self.TAB_KEYS.index(initial_tab))

        footer = QHBoxLayout()
        copy_url_btn = QPushButton("Copy Wi-Fi Endpoint URL")
        copy_url_btn.setObjectName("secondaryBtn")
        copy_url_btn.clicked.connect(self._copy_wifi_url)
        footer.addWidget(copy_url_btn)
        footer.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        root.addLayout(footer)

    def _copy_wifi_url(self) -> None:
        QApplication.clipboard().setText(self._wifi_url)

    @staticmethod
    def _browser(html: str) -> QTextBrowser:
        view = QTextBrowser()
        view.setOpenExternalLinks(True)
        view.setHtml(html)
        return view

    @staticmethod
    def _mongodb_html() -> str:
        return _wrap_html(
            """
            <h2>Connecting to MongoDB / MongoDB Atlas</h2>
            <div class="warn">
              <b>Important:</b> Use your <b>MongoDB Connection URI</b> (starts with
              <code>mongodb+srv://</code> or <code>mongodb://</code>). An Atlas Admin API key
              alone cannot connect directly to a database cluster.
            </div>
            <h3>Step-by-step (MongoDB Atlas)</h3>
            <ol>
              <li>Log in to <b>cloud.mongodb.com</b> and open your Cluster.</li>
              <li>Go to <b>Database Access</b> → add a user with a username &amp; password (Read &amp; Write).</li>
              <li>Go to <b>Network Access</b> → add your current IP address (or <code>0.0.0.0/0</code> for testing).</li>
              <li>Click <b>Connect</b> on your cluster → <b>Drivers</b> → <b>Python</b>.</li>
              <li>Copy the connection string and replace <code>&lt;db_password&gt;</code> with your actual password:</li>
            </ol>
            <pre>mongodb+srv://YOUR_USER:YOUR_PASSWORD@cluster0.xxxxx.mongodb.net/?retryWrites=true&amp;w=majority</pre>
            <h3>Local MongoDB</h3>
            <pre>mongodb://127.0.0.1:27017</pre>
            <h3>Troubleshooting</h3>
            <ul>
              <li><b>Timed out:</b> Check internet access and Atlas Network Access (IP allowlist).</li>
              <li><b>Authentication failed:</b> Re-check username/password; URL-encode special characters like <code>@</code> (<code>%40</code>) or <code>#</code> (<code>%23</code>).</li>
              <li><b>Remember me:</b> Click <b>Test</b> first to ping without interrupting your workspace, then <b>Connect</b>.</li>
            </ul>
            """
        )

    def _wifi_html(self, display_ip: str, port: int) -> str:
        return _wrap_html(
            f"""
            <h2>Connecting Devices via Wi-Fi (HTTP JSON)</h2>
            <ol>
              <li>Select host <b>0.0.0.0 (LAN / ESP32)</b> so other devices on your Wi-Fi can reach this PC (use <b>127.0.0.1</b> only for local testing).</li>
              <li>Click <b>Start Wi-Fi</b>. The server listens on port <b>{port}</b>.</li>
              <li>Verify it is running by opening this URL in your browser:<br>
                <code>http://{display_ip}:{port}/health</code></li>
              <li>Send HTTP <b>POST</b> requests with JSON or a Python dict body to:<br>
                <code>http://{display_ip}:{port}/api/readings</code></li>
            </ol>
            <h3>Example flat JSON (easy!)</h3>
            <pre>{{"device_id": "esp32-01", "temperature": 26.4, "humidity": 58.0, "pressure": 1013.2}}</pre>
            <h3>Example canonical JSON</h3>
            <pre>{{"device_id": "esp32-01", "sensor": "temperature", "value": 26.4, "unit": "C"}}</pre>
            <h3>Quick test from PowerShell</h3>
            <pre>Invoke-RestMethod -Method Post -Uri "http://{display_ip}:{port}/api/readings" `
  -ContentType "application/json" `
  -Body '{{"device_id":"pc-test","temperature":25.3,"humidity":61}}'</pre>
            <h3>Windows Firewall tip</h3>
            <p>If an ESP32 on the same Wi-Fi cannot connect, allow TCP port <b>{port}</b>
            (Private network) in Windows Defender Firewall.</p>
            """
        )

    @staticmethod
    def _bluetooth_html() -> str:
        return _wrap_html(
            f"""
            <h2>Connecting via Bluetooth Low Energy (BLE)</h2>
            <ol>
              <li>Make sure your PC's Bluetooth radio is turned <b>ON</b> and your device is advertising.</li>
              <li>Enter the BLE <b>Characteristic UUID</b> that sends notifications (pre-filled with the project's ESP32 default):
                <pre>{DEFAULT_CHARACTERISTIC_UUID}</pre>
                (Matching Service UUID: <code>{DEFAULT_SERVICE_UUID}</code>)
              </li>
              <li>Click <b>Scan &amp; Connect BLE</b>. Wait ~5 seconds for nearby devices to appear.</li>
              <li>Choose your ESP32 / sensor from the list.</li>
            </ol>
            <h3>Payload format sent over BLE Notify</h3>
            <p>Send UTF-8 JSON (optionally terminated with <code>\\n</code>):</p>
            <pre>{{"device_id":"esp32-01","temperature":24.8,"humidity":55.2}}
{{"device_id":"esp32-01","sensor":"voltage","value":3.31}}</pre>
            <p>Split packets across small BLE MTU chunks are automatically buffered until the complete JSON object arrives.</p>
            <h3>Troubleshooting</h3>
            <ul>
              <li>No devices found? Close phone apps currently connected to the ESP32 — most BLE sensors stop advertising while connected.</li>
              <li>Permission/adapter error? Verify Bluetooth is enabled in Windows Settings → Bluetooth &amp; devices.</li>
            </ul>
            """
        )

    @staticmethod
    def _serial_html() -> str:
        return _wrap_html(
            """
            <h2>Connecting via USB Serial (Arduino / ESP32 / Pico)</h2>
            <ol>
              <li>Plug your microcontroller into USB and close the Arduino Serial Monitor (only one app can hold a COM port at a time).</li>
              <li>Click the refresh icon next to the port dropdown, select your COM port, and choose the matching baud rate (default <b>115200</b>).</li>
              <li>Click <b>Connect Serial</b>.</li>
            </ol>
            <h3>Print one JSON object per line</h3>
            <pre>Serial.println("{\\"device_id\\":\\"esp32\\",\\"temperature\\":24.5,\\"humidity\\":60}");</pre>
            """
        )

    @staticmethod
    def _data_keys_html() -> str:
        return _wrap_html(
            """
            <h2>Selecting Data by Name (JSON / Python Dictionary)</h2>
            <p>Every incoming payload is parsed into named keys (stored as the reading's <code>sensor</code> name):</p>
            <pre>{
  "device_id": "lab-node-1",
  "temperature": 24.5,
  "humidity": 58.2,
  "battery": {"voltage": 3.92}
}</pre>
            <p>This automatically exposes these selectable keys:</p>
            <ul>
              <li><code>temperature</code> → 24.5</li>
              <li><code>humidity</code> → 58.2</li>
              <li><code>battery.voltage</code> → 3.92</li>
            </ul>
            <h3>Binding a key to any graph</h3>
            <ol>
              <li>Add a graph from the left builder menu (Line, Bar, Pie, Histogram, Cumulative Frequency, etc.).</li>
              <li>Right at the top of the graph card, use the <b>Key</b> box to <b>type the exact key name</b> or choose it from the dropdown list.</li>
              <li>Open the gear icon (<b>Settings</b>) to filter by <b>Device ID</b>, change chart type, adjust histogram bins, or toggle Mean / Min / Max / Std Dev / Rate of Change overlays.</li>
              <li>You can also paste raw JSON or a Python dictionary using <b>Paste JSON / Dict</b> in the left panel or bottom toolbar to test graphs without hardware!</li>
            </ol>
            """
        )
