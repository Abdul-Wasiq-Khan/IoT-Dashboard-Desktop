"""Compact statistics display with inline JSON/dict key selector."""

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.analytics.statistics import calculate_statistics


class StatisticsWidget(QWidget):
    def __init__(self, title: str = "Statistics") -> None:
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

        self.summary_label = QLabel("Waiting for data")
        self.summary_label.setStyleSheet("color: #e2e8f0; font-size: 12px;")
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label, 1)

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

    def set_values(self, values: list[float]) -> None:
        stats = calculate_statistics(values)
        if stats["count"] == 0:
            self.summary_label.setText("Count: 0  Mean: --")
            return
        self.summary_label.setText(
            f"Count: {stats['count']}   Mean: {stats['mean']:.2f}\n"
            f"Min: {stats['minimum']:.2f}   Max: {stats['maximum']:.2f}\n"
            f"Std Dev: {stats['standard_deviation']:.2f}"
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

        values = [
            float(r.value) for r in readings
            if (not self.data_key or r.sensor == self.data_key)
            and isinstance(r.value, (int, float))
            and not isinstance(r.value, bool)
        ]
        self.set_values(values)
