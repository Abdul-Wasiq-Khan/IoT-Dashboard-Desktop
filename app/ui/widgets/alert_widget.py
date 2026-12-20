"""Threshold alert widget."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class AlertWidget(QWidget):
    def __init__(self, title: str = "Alerts") -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        self.title_label = QLabel(title)
        self.status_label = QLabel("Normal")
        layout.addWidget(self.title_label)
        layout.addWidget(self.status_label)

    def set_alert(self, active: bool, message: str = "") -> None:
        self.status_label.setText(message if active else "Normal")
        self.status_label.setStyleSheet("color: #ef4444;" if active else "color: #22c55e;")