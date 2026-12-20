"""Compact statistics display."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.analytics.statistics import calculate_statistics


class StatisticsWidget(QWidget):
    def __init__(self, title: str = "Statistics") -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        self.title_label = QLabel(title)
        self.summary_label = QLabel("Waiting for data")
        layout.addWidget(self.title_label)
        layout.addWidget(self.summary_label)

    def set_values(self, values: list[float]) -> None:
        stats = calculate_statistics(values)
        self.summary_label.setText(
            f"Count: {stats['count']}  Mean: {stats['mean'] if stats['mean'] is not None else '--'}"
        )