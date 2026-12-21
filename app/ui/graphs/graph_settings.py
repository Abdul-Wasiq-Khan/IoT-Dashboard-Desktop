"""Graph settings dialog with editable data key (sensor) and device selectors."""

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
)


CHART_TYPE_OPTIONS = [
    ("line_graph", "Line graph"),
    ("scatter_plot", "Scatter plot"),
    ("bar_chart", "Bar chart"),
    ("pie_chart", "Pie chart"),
    ("histogram", "Histogram"),
    ("cumulative_frequency", "Cumulative frequency"),
    ("area_chart", "Area chart"),
    ("box_plot", "Box plot"),
]


class GraphSettingsDialog(QDialog):
    def __init__(
        self,
        title: str,
        device_ids: list[str],
        sensors: list[str],
        settings: dict,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Graph Settings")
        self.setMinimumWidth(400)
        self.setStyleSheet(
            """
            QDialog { background: #0d1321; color: #e2e8f0; }
            QLineEdit, QComboBox, QSpinBox {
                background: #090e1a;
                color: #e2e8f0;
                border: 1px solid #263449;
                border-radius: 6px;
                padding: 6px 8px;
            }
            QCheckBox { color: #cbd5e1; spacing: 6px; }
            QPushButton {
                background: #0284c7;
                color: #f8fafc;
                border: none;
                border-radius: 6px;
                padding: 7px 14px;
                font-weight: 600;
            }
            QPushButton:hover { background: #0369a1; }
            """
        )

        layout = QFormLayout(self)
        layout.setSpacing(10)

        self.title_edit = QLineEdit(settings.get("title", title))

        self.chart_type = QComboBox()
        for key, label in CHART_TYPE_OPTIONS:
            self.chart_type.addItem(label, key)
        current_type = settings.get("chart_type", "line_graph")
        idx = self.chart_type.findData(current_type)
        if idx >= 0:
            self.chart_type.setCurrentIndex(idx)

        self.sensor = QComboBox()
        self.sensor.setEditable(True)
        self.sensor.setPlaceholderText("e.g. temperature (blank = all keys)")
        self.sensor.addItem("")
        for key in sorted({s for s in sensors if s}):
            self.sensor.addItem(key)
        self.sensor.setCurrentText(settings.get("sensor", ""))

        self.device = QComboBox()
        self.device.setEditable(True)
        self.device.setPlaceholderText("Blank = all devices")
        self.device.addItem("")
        for dev in sorted({d for d in device_ids if d}):
            self.device.addItem(dev)
        self.device.setCurrentText(settings.get("device_id", ""))

        self.x_axis = QComboBox()
        self.x_axis.addItems(["timestamp", "sequence"])
        self.x_axis.setCurrentText(settings.get("x_axis", "timestamp"))

        self.y_axis = QComboBox()
        self.y_axis.addItems(["value", "sequence"])
        self.y_axis.setCurrentText(settings.get("y_axis", "value"))

        self.bins_spin = QSpinBox()
        self.bins_spin.setRange(0, 100)
        self.bins_spin.setSpecialValueText("Auto")
        self.bins_spin.setValue(int(settings.get("bins", 0) or 0))

        self.mean = QCheckBox("Mean line")
        self.minimum = QCheckBox("Minimum line")
        self.maximum = QCheckBox("Maximum line")
        self.standard_deviation = QCheckBox("±1 Standard deviation")
        self.rate_of_change = QCheckBox("Rate of change overlay")
        for checkbox, key in (
            (self.mean, "mean"),
            (self.minimum, "minimum"),
            (self.maximum, "maximum"),
            (self.standard_deviation, "standard_deviation"),
            (self.rate_of_change, "rate_of_change"),
        ):
            checkbox.setChecked(bool(settings.get(key, False)))

        hint = QLabel("Tip: Type any JSON/dict field name in 'Data key' (e.g. temperature, humidity, battery.voltage).")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #64748b; font-size: 11px;")

        layout.addRow("Title", self.title_edit)
        layout.addRow("Chart type", self.chart_type)
        layout.addRow("Data key (name)", self.sensor)
        layout.addRow("", hint)
        layout.addRow("Device ID filter", self.device)
        layout.addRow("X axis", self.x_axis)
        layout.addRow("Y axis", self.y_axis)
        layout.addRow("Histogram bins", self.bins_spin)
        layout.addRow("Overlays", self.mean)
        layout.addRow("", self.minimum)
        layout.addRow("", self.maximum)
        layout.addRow("", self.standard_deviation)
        layout.addRow("", self.rate_of_change)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {
            "title": self.title_edit.text().strip() or "Graph",
            "chart_type": self.chart_type.currentData(),
            "device_id": self.device.currentText().strip(),
            "sensor": self.sensor.currentText().strip(),
            "x_axis": self.x_axis.currentText(),
            "y_axis": self.y_axis.currentText(),
            "bins": int(self.bins_spin.value()),
            "mean": self.mean.isChecked(),
            "minimum": self.minimum.isChecked(),
            "maximum": self.maximum.isChecked(),
            "standard_deviation": self.standard_deviation.isChecked(),
            "rate_of_change": self.rate_of_change.isChecked(),
        }
