"""Interactive live and historical graph widget."""

from datetime import datetime, timedelta, timezone

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.analytics.derivatives import rate_of_change
from app.analytics.statistics import calculate_statistics
from app.models.sensor_reading import SensorReading
from app.ui.dialogs.time_range_dialog import TimeRangeDialog
from app.ui.graphs.graph_context_menu import GraphContextMenu
from app.ui.graphs.graph_settings import GraphSettingsDialog


class GraphWidget(QWidget):
    def __init__(self, title: str = "Live graph") -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        self.title_label = QLabel(title)
        self.summary_label = QLabel("Waiting for data")
        self.plot = pg.PlotWidget()
        self.plot.showGrid(x=True, y=True)
        self.plot.setLabel("bottom", "Time")
        self.plot.setLabel("left", "Value")
        self.curve = self.plot.plot(pen=pg.mkPen("#38bdf8", width=2))
        self.mean_line = pg.InfiniteLine(pen=pg.mkPen("#22c55e", style=Qt.DashLine), movable=False)
        self.minimum_line = pg.InfiniteLine(pen=pg.mkPen("#ef4444", style=Qt.DotLine), movable=False)
        self.maximum_line = pg.InfiniteLine(pen=pg.mkPen("#f97316", style=Qt.DotLine), movable=False)
        self.change_curve = self.plot.plot(pen=pg.mkPen("#a78bfa", width=2))
        layout.addWidget(self.title_label)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.plot)
        self.settings = {
            "title": title,
            "device_id": "",
            "sensor": "",
            "x_axis": "timestamp",
            "y_axis": "value",
            "mean": False,
            "minimum": False,
            "maximum": False,
            "standard_deviation": False,
            "rate_of_change": False,
        }
        self.time_range = {"mode": "live", "start": None, "end": None}
        self._readings: list[SensorReading] = []
        self._crosshair = pg.InfiniteLine(pos=0, angle=90, movable=True)
        self.plot.addItem(self._crosshair)
        self._crosshair_label = pg.TextItem(anchor=(0, 1))
        self.plot.addItem(self._crosshair_label)
        self.plot.scene().sigMouseMoved.connect(self._mouse_moved)
        self.plot.scene().sigMouseClicked.connect(self._mouse_clicked)

    def configure(self, settings: dict) -> None:
        self.settings.update(settings)
        self.title_label.setText(self.settings["title"])

    def set_readings(self, readings: list[SensorReading]) -> None:
        self._readings = readings
        self.update_readings(readings)

    def update_readings(self, readings: list[SensorReading]) -> None:
        readings = self._apply_time_range(readings)
        self._readings = readings
        numeric = [
            reading for reading in readings
            if isinstance(reading.value, (int, float)) and not isinstance(reading.value, bool)
        ]
        if not numeric:
            self.curve.setData([], [])
            self.summary_label.setText("No numeric samples")
            return
        if self.settings["x_axis"] == "sequence":
            x_values = [
                float(reading.sequence) if reading.sequence is not None
                else float(index)
                for index, reading in enumerate(numeric)
            ]
        else:
            x_values = [
                reading.received_timestamp.timestamp()
                for reading in numeric
            ]
        y_values = [float(reading.value) for reading in numeric]
        self.curve.setData(x_values, y_values)
        stats = calculate_statistics(y_values)
        parts = [f"Samples: {stats['count']}"]
        if self.settings["mean"]:
            parts.append(f"Mean: {stats['mean']:.2f}")
        if self.settings["minimum"]:
            parts.append(f"Min: {stats['minimum']:.2f}")
        if self.settings["maximum"]:
            parts.append(f"Max: {stats['maximum']:.2f}")
        if self.settings["standard_deviation"]:
            parts.append(f"Std Dev: {stats['standard_deviation']:.2f}")
        self.summary_label.setText("  ".join(parts))
        self._update_overlays(stats)
        if self.settings["rate_of_change"]:
            changes = rate_of_change(x_values, y_values)
            self.change_curve.setData(x_values[1:], changes)
            self.change_curve.setVisible(True)
        else:
            self.change_curve.setVisible(False)

    def _apply_time_range(self, readings: list[SensorReading]) -> list[SensorReading]:
        mode = self.time_range.get("mode", "live")
        if mode == "live":
            return readings
        now = datetime.now(timezone.utc)
        durations = {
            "last 5 minutes": timedelta(minutes=5),
            "last hour": timedelta(hours=1),
            "last 24 hours": timedelta(hours=24),
        }
        if mode in durations:
            cutoff = now - durations[mode]
            return [reading for reading in readings if reading.received_timestamp >= cutoff]
        if mode == "custom":
            try:
                start = datetime.fromisoformat(str(self.time_range["start"]))
                end = datetime.fromisoformat(str(self.time_range["end"]))
                if start.tzinfo is None:
                    start = start.replace(tzinfo=timezone.utc)
                if end.tzinfo is None:
                    end = end.replace(tzinfo=timezone.utc)
                return [
                    reading for reading in readings
                    if start <= reading.received_timestamp <= end
                ]
            except (KeyError, TypeError, ValueError):
                return readings
        return readings

    def _update_overlays(self, stats: dict) -> None:
        for line in (self.mean_line, self.minimum_line, self.maximum_line):
            if line in self.plot.items:
                self.plot.removeItem(line)
        if self.settings["mean"] and stats["mean"] is not None:
            self.mean_line.setPos(stats["mean"])
            self.plot.addItem(self.mean_line)
        if self.settings["minimum"] and stats["minimum"] is not None:
            self.minimum_line.setPos(stats["minimum"])
            self.plot.addItem(self.minimum_line)
        if self.settings["maximum"] and stats["maximum"] is not None:
            self.maximum_line.setPos(stats["maximum"])
            self.plot.addItem(self.maximum_line)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        menu = GraphContextMenu(self)
        menu.settings_action.triggered.connect(self.open_settings)
        menu.time_range_action.triggered.connect(self.open_time_range)
        menu.delete_action.triggered.connect(self.deleteLater)
        menu.exec(event.globalPos())

    def open_settings(self) -> None:
        device_ids = sorted({reading.device_id for reading in self._readings})
        sensors = sorted({reading.sensor for reading in self._readings})
        dialog = GraphSettingsDialog(
            self.settings["title"],
            device_ids,
            sensors,
            self.settings,
            self,
        )
        if dialog.exec() == dialog.Accepted:
            self.configure(dialog.values())
            self.update_readings(self._readings)

    def open_time_range(self) -> None:
        dialog = TimeRangeDialog(self.time_range, self)
        if dialog.exec() == dialog.Accepted:
            self.time_range = dialog.values()
            self.update_readings(self._readings)

    def _mouse_moved(self, point) -> None:
        if not self.plot.sceneBoundingRect().contains(point):
            return
        view_point = self.plot.plotItem.vb.mapSceneToView(point)
        self._crosshair.setPos(view_point.x())
        self._crosshair_label.setPos(view_point.x(), view_point.y())
        self._crosshair_label.setText(f"x={view_point.x():.2f}\ny={view_point.y():.2f}")

    def _mouse_clicked(self, event) -> None:
        if not event.isAccepted():
            return
        point = event.scenePos()
        if not self.plot.sceneBoundingRect().contains(point):
            return
        view_point = self.plot.plotItem.vb.mapSceneToView(point)
        self._crosshair.setPos(view_point.x())
        nearest = min(
            self._readings,
            key=lambda reading: abs(
                (
                    float(reading.sequence)
                    if self.settings["x_axis"] == "sequence" and reading.sequence is not None
                    else reading.received_timestamp.timestamp()
                ) - view_point.x()
            ),
            default=None,
        )
        if nearest is not None:
            timestamp = nearest.received_timestamp.isoformat(timespec="seconds")
            self._crosshair_label.setPos(view_point.x(), view_point.y())
            self._crosshair_label.setText(
                f"{timestamp}\nValue={nearest.value}"
            )