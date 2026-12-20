"""Live and historical time range selection."""

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout
from PySide6.QtWidgets import QDateTimeEdit
from PySide6.QtCore import QDateTime


class TimeRangeDialog(QDialog):
    def __init__(self, settings: dict, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Time Range")
        layout = QFormLayout(self)
        self.mode = QComboBox()
        self.mode.addItems(["live", "last 5 minutes", "last hour", "last 24 hours", "custom"])
        self.mode.setCurrentText(settings.get("mode", "live"))
        self.start = QDateTimeEdit(QDateTime.currentDateTime())
        self.end = QDateTimeEdit(QDateTime.currentDateTime())
        self.start.setCalendarPopup(True)
        self.end.setCalendarPopup(True)
        layout.addRow("Range", self.mode)
        layout.addRow("Start", self.start)
        layout.addRow("End", self.end)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {
            "mode": self.mode.currentText(),
            "start": self.start.dateTime().toPython().isoformat(),
            "end": self.end.dateTime().toPython().isoformat(),
        }