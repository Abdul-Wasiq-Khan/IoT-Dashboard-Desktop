"""Dialog to paste raw JSON or Python dictionary payloads directly into the dashboard."""

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
)

from app.data_processing.data_normalizer import normalize_message, parse_payload_text


_SAMPLE_PAYLOAD = """[
  {"device_id": "esp32-01", "temperature": 23.4, "humidity": 56.0, "pressure": 1012.8},
  {"device_id": "esp32-01", "temperature": 24.1, "humidity": 55.2, "pressure": 1013.0},
  {"device_id": "esp32-01", "temperature": 25.0, "humidity": 54.5, "pressure": 1013.2},
  {"device_id": "esp32-01", "temperature": 24.6, "humidity": 57.1, "pressure": 1012.9}
]"""


class PasteDataDialog(QDialog):
    """Parse pasted JSON or Python dict literals into SensorReading objects."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Paste JSON / Python Dictionary")
        self.resize(580, 420)
        self.parsed_readings: list = []
        self.setStyleSheet(
            """
            QDialog { background: #0d1321; color: #e2e8f0; }
            QPlainTextEdit, QLineEdit {
                background: #090e1a;
                color: #e2e8f0;
                border: 1px solid #263449;
                border-radius: 6px;
                padding: 8px;
                font-family: Consolas, 'Courier New', monospace;
            }
            QPushButton {
                background: #0284c7;
                color: #f8fafc;
                border: none;
                border-radius: 6px;
                padding: 7px 16px;
                font-weight: 600;
            }
            QPushButton:hover { background: #0369a1; }
            """
        )

        layout = QVBoxLayout(self)
        info = QLabel(
            "Paste a JSON object, a Python dictionary (single quotes OK), or a list of dicts.\n"
            "Every key (e.g. temperature, humidity, pressure) becomes selectable by name in every graph."
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #94a3b8;")
        layout.addWidget(info)

        form = QFormLayout()
        self.device_edit = QLineEdit("manual-input")
        form.addRow("Default Device ID:", self.device_edit)
        layout.addLayout(form)

        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText(_SAMPLE_PAYLOAD)
        layout.addWidget(self.editor, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok_btn = buttons.button(QDialogButtonBox.Ok)
        ok_btn.setText("Load into Dashboard")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate_and_accept(self) -> None:
        raw_text = self.editor.toPlainText().strip()
        if not raw_text:
            QMessageBox.warning(self, "Empty Input", "Paste a JSON object or Python dictionary first.")
            return
        try:
            payload = parse_payload_text(raw_text)
            readings = normalize_message(
                payload,
                "import",
                allow_default_device=True,
                default_device_id=self.device_edit.text().strip() or "manual-input",
                allow_flat_dict=True,
            )
            if not readings:
                raise ValueError("No readable fields found.")
            self.parsed_readings = readings
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "Could Not Parse Data", str(exc))
