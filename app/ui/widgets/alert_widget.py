"""Threshold alert widget with inline JSON/dict key selector."""

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class AlertWidget(QWidget):
    def __init__(self, title: str = "Alerts") -> None:
        super().__init__()
        self.data_key: str = ""
        self._readings: list = []
        self._updating = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        header = QHBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("color: #93c5fd; font-weight: 700; font-size: 12px;")
        header.addWidget(self.title_label, 1)

        self.key_selector = QComboBox()
        self.key_selector.setEditable(True)
        self.key_selector.setMaximumWidth(120)
        self.key_selector.setPlaceholderText("key")
        self.key_selector.setStyleSheet("font-size: 10px; padding: 2px 5px;")
        self.key_selector.currentTextChanged.connect(self._on_key_changed)
        header.addWidget(self.key_selector)

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(22, 22)
        close_btn.setStyleSheet("padding: 0; text-align: center; font-size: 11px;")
        close_btn.clicked.connect(self._delete)
        header.addWidget(close_btn)
        layout.addLayout(header)

        self.status_label = QLabel("Normal")
        self.status_label.setStyleSheet("color: #34d399; font-size: 15px; font-weight: 600;")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label, 1)

    def _delete(self) -> None:
        parent = self.parentWidget()
        if parent is not None and parent.objectName() == "dashboardWidget":
            parent.deleteLater()
        else:
            self.deleteLater()

    def _on_key_changed(self, text: str) -> None:
        if self._updating:
            return
        self.data_key = text.strip()
        self.update_readings(self._readings)

    def set_alert(self, active: bool, message: str = "") -> None:
        self.status_label.setText(message if active else "Normal")
        self.status_label.setStyleSheet(
            "color: #fb7185; font-size: 14px; font-weight: 600;"
            if active
            else "color: #34d399; font-size: 15px; font-weight: 600;"
        )

    def update_readings(self, readings: list) -> None:
        self._readings = list(readings)
        keys = sorted({r.sensor for r in readings if r.sensor})
        self._updating = True
        try:
            self.key_selector.clear()
            self.key_selector.addItem("")
            for k in keys:
                self.key_selector.addItem(k)
            self.key_selector.setCurrentText(self.data_key)
        finally:
            self._updating = False

        filtered = [r for r in readings if not self.data_key or r.sensor == self.data_key]
        if filtered:
            self.set_alert(False, "")
            self.status_label.setText(f"Normal · {filtered[-1].sensor} = {filtered[-1].value}")
