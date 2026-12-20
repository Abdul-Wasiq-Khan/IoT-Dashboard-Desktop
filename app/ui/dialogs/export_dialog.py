"""Export options dialog."""

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit


class ExportDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export Readings")
        layout = QFormLayout(self)
        self.device = QLineEdit()
        self.sensor = QLineEdit()
        layout.addRow("Device", self.device)
        layout.addRow("Sensor", self.sensor)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)