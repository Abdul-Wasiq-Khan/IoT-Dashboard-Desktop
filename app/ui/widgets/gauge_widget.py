"""Gauge-style numeric widget implemented with Qt primitives."""

from PySide6.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget


class GaugeWidget(QWidget):
    def __init__(self, title: str = "Gauge", minimum: float = 0.0, maximum: float = 100.0) -> None:
        super().__init__()
        self.minimum = minimum
        self.maximum = maximum
        layout = QVBoxLayout(self)
        self.title_label = QLabel(title)
        self.value_label = QLabel("--")
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.bar)

    def set_value(self, value: float) -> None:
        span = self.maximum - self.minimum
        percent = 0 if span <= 0 else int(round((value - self.minimum) / span * 100))
        percent = max(0, min(100, percent))
        self.value_label.setText(f"{value:.2f}")
        self.bar.setValue(percent)