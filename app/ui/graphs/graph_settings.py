"""Graph settings dialog."""

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
)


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
        layout = QFormLayout(self)
        self.title_edit = QLineEdit(settings.get("title", title))
        self.device = QComboBox()
        self.device.addItems(sorted(set(device_ids)))
        if settings.get("device_id") in device_ids:
            self.device.setCurrentText(settings["device_id"])
        self.sensor = QComboBox()
        self.sensor.addItems(sorted(set(sensors)))
        if settings.get("sensor") in sensors:
            self.sensor.setCurrentText(settings["sensor"])
        self.x_axis = QComboBox()
        self.x_axis.addItems(["timestamp", "sequence"])
        self.x_axis.setCurrentText(settings.get("x_axis", "timestamp"))
        self.y_axis = QComboBox()
        self.y_axis.addItems(["value"])
        self.y_axis.setCurrentText("value")
        self.mean = QCheckBox("Mean")
        self.minimum = QCheckBox("Minimum")
        self.maximum = QCheckBox("Maximum")
        self.standard_deviation = QCheckBox("Standard deviation")
        self.rate_of_change = QCheckBox("Rate of change")
        for checkbox, key in (
            (self.mean, "mean"),
            (self.minimum, "minimum"),
            (self.maximum, "maximum"),
            (self.standard_deviation, "standard_deviation"),
            (self.rate_of_change, "rate_of_change"),
        ):
            checkbox.setChecked(bool(settings.get(key, False)))
        layout.addRow("Title", self.title_edit)
        layout.addRow("Device", self.device)
        layout.addRow("Sensor", self.sensor)
        layout.addRow("X axis", self.x_axis)
        layout.addRow("Y axis", self.y_axis)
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
            "device_id": self.device.currentText(),
            "sensor": self.sensor.currentText(),
            "x_axis": self.x_axis.currentText(),
            "y_axis": self.y_axis.currentText(),
            "mean": self.mean.isChecked(),
            "minimum": self.minimum.isChecked(),
            "maximum": self.maximum.isChecked(),
            "standard_deviation": self.standard_deviation.isChecked(),
            "rate_of_change": self.rate_of_change.isChecked(),
        }