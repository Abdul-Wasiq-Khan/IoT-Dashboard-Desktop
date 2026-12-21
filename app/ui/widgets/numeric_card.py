"""Numeric value card widget with inline JSON/dict key selector."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class NumericCard(QWidget):
    def __init__(self, title: str = "Numeric Value") -> None:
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

        self.value_label = QLabel("--")
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setStyleSheet("font-size: 32px; font-weight: 700; color: #5fd3e6;")
        layout.addWidget(self.value_label, 1)

        self.unit_label = QLabel("Waiting for data")
        self.unit_label.setAlignment(Qt.AlignCenter)
        self.unit_label.setStyleSheet("font-size: 10px; color: #64748b;")
        layout.addWidget(self.unit_label)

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

    def set_value(self, value: float | int | str) -> None:
        self.value_label.setText(str(value))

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
            if self.key_selector.lineEdit():
                self.key_selector.lineEdit().setCursorPosition(0)
        finally:
            self._updating = False

        filtered = [r for r in readings if not self.data_key or r.sensor == self.data_key]
        if not filtered:
            self.value_label.setText("--")
            self.unit_label.setText(f"No data for '{self.data_key}'" if self.data_key else "Waiting for data")
            return
        latest = filtered[-1]
        val = latest.value
        self.value_label.setText(f"{val:.2f}" if isinstance(val, float) else str(val))
        self.unit_label.setText(f"{latest.sensor}{(' · ' + latest.unit) if latest.unit else ''}")
