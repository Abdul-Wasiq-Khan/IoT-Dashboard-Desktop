"""Gauge-style numeric widget with inline JSON/dict key selector."""

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget


class GaugeWidget(QWidget):
    def __init__(self, title: str = "Gauge", minimum: float = 0.0, maximum: float = 100.0) -> None:
        super().__init__()
        self.minimum = minimum
        self.maximum = maximum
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
        self.value_label.setStyleSheet("font-size: 24px; font-weight: 700; color: #5fd3e6;")
        layout.addWidget(self.value_label)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setStyleSheet(
            """
            QProgressBar { background: #090e1a; border: 1px solid #263449; border-radius: 6px; height: 18px; text-align: center; color: #e2e8f0; }
            QProgressBar::chunk { background: #0284c7; border-radius: 5px; }
            """
        )
        layout.addWidget(self.bar)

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

    def set_value(self, value: float) -> None:
        span = self.maximum - self.minimum
        percent = 0 if span <= 0 else int(round((value - self.minimum) / span * 100))
        percent = max(0, min(100, percent))
        self.value_label.setText(f"{value:.2f}")
        self.bar.setValue(percent)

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

        numeric = [
            r for r in readings
            if (not self.data_key or r.sensor == self.data_key)
            and isinstance(r.value, (int, float))
            and not isinstance(r.value, bool)
        ]
        if not numeric:
            self.value_label.setText("--")
            self.bar.setValue(0)
            return
        self.set_value(float(numeric[-1].value))
