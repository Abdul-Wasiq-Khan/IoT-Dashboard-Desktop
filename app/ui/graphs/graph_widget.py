"""Dark-themed Matplotlib interactive graph widget with inline data-key selector."""

from datetime import datetime, timedelta, timezone

import matplotlib
matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
import matplotlib.dates as mdates
from matplotlib.figure import Figure
import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.analytics.derivatives import rate_of_change
from app.analytics.statistics import calculate_statistics
from app.models.sensor_reading import SensorReading
from app.ui.dialogs.time_range_dialog import TimeRangeDialog
from app.ui.graphs.graph_context_menu import GraphContextMenu
from app.ui.graphs.graph_settings import CHART_TYPE_OPTIONS, GraphSettingsDialog


# Reference dark palette inspired by scientific dark-navy PyQt/Matplotlib UI
BG_FIGURE = "#0d1321"
BG_AXES = "#101726"
GRID_COLOR = "#1f2a3d"
SPINE_COLOR = "#334155"
TEXT_COLOR = "#cbd5e1"
MUTED_TEXT = "#64748b"
CYAN = "#5fd3e6"
VIOLET = "#a78bfa"
EMERALD = "#34d399"
AMBER = "#fbbf24"
CORAL = "#fb7185"
YELLOW_DOT = "#fde047"
SLICE_PALETTE = [CYAN, VIOLET, EMERALD, AMBER, CORAL, "#60a5fa", "#f472b6", "#2dd4bf"]


class GraphWidget(QWidget):
    """Matplotlib-backed dashboard chart with inline JSON/dict key name selector."""

    selected = Signal(object)
    settings_changed = Signal()

    CHART_TYPES = {key for key, _ in CHART_TYPE_OPTIONS}

    def __init__(self, title: str = "Live graph", chart_type: str = "line_graph") -> None:
        super().__init__()
        self.graph_type = chart_type if chart_type in self.CHART_TYPES else "line_graph"
        self.settings = {
            "title": title,
            "chart_type": self.graph_type,
            "device_id": "",
            "sensor": "",
            "x_axis": "timestamp",
            "y_axis": "value",
            "bins": 0,
            "mean": False,
            "minimum": False,
            "maximum": False,
            "standard_deviation": False,
            "rate_of_change": False,
        }
        self.time_range = {"mode": "live", "start": None, "end": None}
        self._readings: list[SensorReading] = []
        self._available_keys: list[str] = []
        self._available_devices: list[str] = []
        self._updating_combo = False
        self.last_stats_text = "Waiting for data"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(4)

        # Compact inline control header: Title | Key selector | Settings | Remove
        header = QHBoxLayout()
        header.setContentsMargins(2, 0, 2, 0)
        header.setSpacing(6)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("color: #f8fafc; font-weight: 700; font-size: 12px;")
        header.addWidget(self.title_label, 1)

        key_lbl = QLabel("Key:")
        key_lbl.setStyleSheet("color: #93c5fd; font-size: 11px; font-weight: 600;")
        header.addWidget(key_lbl)

        self.key_selector = QComboBox()
        self.key_selector.setEditable(True)
        self.key_selector.setMinimumWidth(115)
        self.key_selector.setMaximumWidth(180)
        self.key_selector.setPlaceholderText("all keys")
        self.key_selector.setToolTip(
            "Type or select the exact JSON / dictionary key name to plot (e.g. temperature, humidity)."
        )
        self.key_selector.setStyleSheet(
            """
            QComboBox {
                background: #090e1a;
                color: #e2e8f0;
                border: 1px solid #263449;
                border-radius: 5px;
                padding: 2px 6px;
                font-size: 11px;
            }
            QComboBox:focus { border-color: #38bdf8; }
            """
        )
        self.key_selector.currentTextChanged.connect(self._on_key_edited)
        header.addWidget(self.key_selector)

        self.settings_btn = QPushButton("⚙")
        self.settings_btn.setFixedSize(26, 24)
        self.settings_btn.setToolTip("Graph settings (chart type, device filter, overlays)")
        self.settings_btn.setStyleSheet(self._mini_btn_qss())
        self.settings_btn.clicked.connect(self.open_settings)
        header.addWidget(self.settings_btn)

        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(26, 24)
        self.close_btn.setToolTip("Remove this chart")
        self.close_btn.setStyleSheet(self._mini_btn_qss(hover="#ef4444"))
        self.close_btn.clicked.connect(self._request_delete)
        header.addWidget(self.close_btn)

        layout.addLayout(header)

        # Matplotlib Figure & Canvas
        self.figure = Figure(figsize=(5.2, 3.2), dpi=100, facecolor=BG_FIGURE)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setStyleSheet(f"background: {BG_FIGURE}; border: 1px solid #1e293b; border-radius: 4px;")
        self.ax = self.figure.add_subplot(111)
        self._style_axes(self.ax)
        self.canvas.mpl_connect("button_press_event", self._on_canvas_click)
        layout.addWidget(self.canvas, 1)

        # Crisp summary readout line directly under chart
        self.summary_label = QLabel(self._format_label() + " · Waiting for data")
        self.summary_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
        layout.addWidget(self.summary_label)

        self._render_empty_state("Waiting for data — connect Wi-Fi / BLE / Serial or paste JSON/dict")

    @staticmethod
    def _mini_btn_qss(hover: str = "#38bdf8") -> str:
        return (
            f"QPushButton {{ background: #142038; color: #cbd5e1; border: 1px solid #263449; "
            f"border-radius: 5px; padding: 0px; text-align: center; font-size: 12px; }}"
            f"QPushButton:hover {{ border-color: {hover}; color: #f8fafc; }}"
        )

    def _format_label(self) -> str:
        return self.graph_type.replace("_", " ").title()

    def _request_delete(self) -> None:
        parent = self.parentWidget()
        if parent is not None and parent.objectName() == "dashboardWidget":
            parent.deleteLater()
        else:
            self.deleteLater()

    def _on_canvas_click(self, event) -> None:
        self.selected.emit(self)

    def mousePressEvent(self, event) -> None:
        self.selected.emit(self)
        super().mousePressEvent(event)

    def _on_key_edited(self, text: str) -> None:
        if self._updating_combo:
            return
        self.settings["sensor"] = text.strip()
        self.settings_changed.emit()
        self.update_readings(self._readings)

    def set_available_sources(self, keys: list[str], devices: list[str]) -> None:
        """Populate dropdown suggestions without disturbing the user's typed key."""
        clean_keys = sorted({k for k in keys if k})
        clean_devices = sorted({d for d in devices if d})
        if clean_keys == self._available_keys and clean_devices == self._available_devices:
            return
        self._available_keys = clean_keys
        self._available_devices = clean_devices
        self._updating_combo = True
        try:
            current = self.settings.get("sensor", "")
            self.key_selector.clear()
            self.key_selector.addItem("")
            for key in clean_keys:
                self.key_selector.addItem(key)
            self.key_selector.setCurrentText(current)
        finally:
            self._updating_combo = False

    def configure(self, settings: dict) -> None:
        self.settings.update(settings)
        new_chart_type = self.settings.get("chart_type", self.graph_type)
        if new_chart_type in self.CHART_TYPES:
            self.graph_type = new_chart_type
        self.title_label.setText(self.settings["title"])
        self._updating_combo = True
        try:
            self.key_selector.setCurrentText(self.settings.get("sensor", ""))
        finally:
            self._updating_combo = False

    def set_readings(self, readings: list[SensorReading]) -> None:
        self.update_readings(readings)

    def _filter_readings(self, readings: list[SensorReading]) -> list[SensorReading]:
        configured_device = (self.settings.get("device_id") or "").strip()
        configured_sensor = (self.settings.get("sensor") or "").strip()
        filtered = [
            reading for reading in readings
            if (not configured_device or reading.device_id == configured_device)
            and (not configured_sensor or reading.sensor == configured_sensor)
        ]
        return self._apply_time_range(filtered)

    def update_readings(self, readings: list[SensorReading]) -> None:
        self._readings = list(readings)
        all_keys = sorted({r.sensor for r in self._readings if r.sensor})
        all_devices = sorted({r.device_id for r in self._readings if r.device_id})
        self.set_available_sources(all_keys, all_devices)

        filtered = self._filter_readings(self._readings)
        numeric = [
            reading for reading in filtered
            if isinstance(reading.value, (int, float)) and not isinstance(reading.value, bool)
        ]

        if not numeric:
            target = self.settings.get("sensor", "").strip()
            msg = f"No numeric data for key '{target}'" if target else "Waiting for data"
            self._render_empty_state(msg)
            self.summary_label.setText(f"{self._format_label()} · {msg}")
            self.last_stats_text = self.summary_label.text()
            return

        use_seq_x = self.settings.get("x_axis") == "sequence"
        if use_seq_x:
            x_numeric = [
                float(reading.sequence) if reading.sequence is not None else float(index)
                for index, reading in enumerate(numeric)
            ]
            x_plot = x_numeric
        else:
            x_numeric = [reading.received_timestamp.timestamp() for reading in numeric]
            x_plot = [reading.received_timestamp for reading in numeric]

        y_values = [
            (
                float(reading.sequence)
                if self.settings.get("y_axis") == "sequence" and reading.sequence is not None
                else float(reading.value)
            )
            for reading in numeric
        ]
        stats = calculate_statistics(y_values)
        self._render_chart(numeric, x_numeric, x_plot, y_values, stats, use_seq_x)

        parts = [self._format_label()]
        key_name = self.settings.get("sensor", "").strip()
        if key_name:
            parts.append(f"Key: {key_name}")
        parts.append(f"Samples: {stats['count']}")
        if stats.get("mean") is not None:
            parts.append(f"Mean: {stats['mean']:.2f}")
        if stats.get("minimum") is not None and stats.get("maximum") is not None:
            parts.append(f"Min: {stats['minimum']:.2f}  Max: {stats['maximum']:.2f}")
        if self.settings.get("standard_deviation") and stats.get("standard_deviation") is not None:
            parts.append(f"Std: {stats['standard_deviation']:.2f}")
        self.summary_label.setText("  ·  ".join(parts))
        self.last_stats_text = self.summary_label.text()

    def _style_axes(self, ax) -> None:
        ax.set_facecolor(BG_AXES)
        for spine in ax.spines.values():
            spine.set_color(SPINE_COLOR)
            spine.set_linewidth(0.8)
        ax.tick_params(colors=TEXT_COLOR, labelsize=8)
        ax.xaxis.label.set_color(TEXT_COLOR)
        ax.yaxis.label.set_color(TEXT_COLOR)
        ax.xaxis.label.set_fontsize(9)
        ax.yaxis.label.set_fontsize(9)
        ax.grid(True, color=GRID_COLOR, linewidth=0.7, alpha=0.9)
        ax.set_axisbelow(True)

    def _render_empty_state(self, message: str) -> None:
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)
        self._style_axes(self.ax)
        self.ax.set_xlim(0, 10)
        self.ax.set_ylim(0, 10)
        self.ax.text(
            5,
            5,
            message,
            color=MUTED_TEXT,
            ha="center",
            va="center",
            fontsize=9,
            wrap=True,
        )
        self.ax.set_xlabel("Time" if self.settings.get("x_axis") != "sequence" else "Sequence")
        self.ax.set_ylabel(self.settings.get("sensor") or "Value")
        self.figure.tight_layout(pad=1.0)
        self.canvas.draw_idle()

    def _draw_stat_overlays(self, ax, stats: dict) -> None:
        if self.settings.get("mean") and stats.get("mean") is not None:
            ax.axhline(stats["mean"], color=EMERALD, linestyle="--", linewidth=1.2, label=f"Mean ({stats['mean']:.2f})")
        if self.settings.get("minimum") and stats.get("minimum") is not None:
            ax.axhline(stats["minimum"], color=CORAL, linestyle=":", linewidth=1.2, label=f"Min ({stats['minimum']:.2f})")
        if self.settings.get("maximum") and stats.get("maximum") is not None:
            ax.axhline(stats["maximum"], color="#fb923c", linestyle=":", linewidth=1.2, label=f"Max ({stats['maximum']:.2f})")
        std_dev = stats.get("standard_deviation")
        if self.settings.get("standard_deviation") and std_dev is not None and stats.get("mean") is not None:
            ax.axhline(stats["mean"] + std_dev, color=AMBER, linestyle="--", linewidth=1.0, alpha=0.85, label="+1σ")
            ax.axhline(stats["mean"] - std_dev, color=AMBER, linestyle="--", linewidth=1.0, alpha=0.85, label="-1σ")

    def _apply_dark_legend(self, ax) -> None:
        handles, labels = ax.get_legend_handles_labels()
        if handles:
            leg = ax.legend(
                loc="upper right",
                fontsize=7.5,
                facecolor="#0f172a",
                edgecolor=SPINE_COLOR,
                labelcolor="#e2e8f0",
                framealpha=0.92,
            )
            if leg:
                leg.get_frame().set_linewidth(0.8)

    def _apply_time_ticks(self, ax) -> None:
        from matplotlib.ticker import MaxNLocator

        ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
        self.figure.autofmt_xdate(rotation=0, ha="center")

    def _render_chart(
        self,
        readings: list[SensorReading],
        x_numeric: list[float],
        x_plot: list,
        y_values: list[float],
        stats: dict,
        use_seq_x: bool,
    ) -> None:
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)
        ax = self.ax
        self._style_axes(ax)

        key_label = self.settings.get("sensor") or self.settings.get("y_axis", "value").replace("_", " ").title()
        x_label = "Sequence" if use_seq_x else "Time (UTC)"

        if self.graph_type == "line_graph":
            ax.plot(x_plot, y_values, color=CYAN, linewidth=2.0, label=key_label or "Current")
            # Yellow endpoint marker echoing the reference scientific plot style
            if x_plot and y_values:
                ax.scatter([x_plot[-1]], [y_values[-1]], color=YELLOW_DOT, edgecolor="#ffffff", s=46, zorder=5, linewidth=0.9)
            self._draw_stat_overlays(ax, stats)
            if self.settings.get("rate_of_change") and len(y_values) >= 2:
                changes = rate_of_change(x_numeric, y_values)
                ax.plot(x_plot[1:], changes, color=VIOLET, linestyle="--", linewidth=1.3, label="Rate of change")
            ax.set_xlabel(x_label)
            ax.set_ylabel(key_label)
            if not use_seq_x:
                self._apply_time_ticks(ax)
            self._apply_dark_legend(ax)

        elif self.graph_type == "area_chart":
            ax.plot(x_plot, y_values, color=CYAN, linewidth=1.9, label=key_label or "Current")
            ax.fill_between(x_plot, y_values, min(0, min(y_values)), color=CYAN, alpha=0.22)
            self._draw_stat_overlays(ax, stats)
            ax.set_xlabel(x_label)
            ax.set_ylabel(key_label)
            if not use_seq_x:
                self._apply_time_ticks(ax)
            self._apply_dark_legend(ax)

        elif self.graph_type == "scatter_plot":
            ax.scatter(x_plot, y_values, color=CYAN, edgecolor="#bae6fd", s=34, alpha=0.9, linewidth=0.6, label=key_label)
            self._draw_stat_overlays(ax, stats)
            if self.settings.get("rate_of_change") and len(y_values) >= 2:
                changes = rate_of_change(x_numeric, y_values)
                ax.plot(x_plot[1:], changes, color=VIOLET, linestyle="--", linewidth=1.3, label="Rate of change")
            ax.set_xlabel(x_label)
            ax.set_ylabel(key_label)
            if not use_seq_x:
                self._apply_time_ticks(ax)
            self._apply_dark_legend(ax)

        elif self.graph_type == "bar_chart":
            display_count = min(len(y_values), 60)
            slice_y = y_values[-display_count:]
            indices = np.arange(len(slice_y))
            ax.bar(indices, slice_y, color=CYAN, edgecolor="#0284c7", linewidth=0.5, width=0.72, alpha=0.92, label=key_label)
            self._draw_stat_overlays(ax, stats)
            ax.set_xlabel("Sample #")
            ax.set_ylabel(key_label)
            self._apply_dark_legend(ax)

        elif self.graph_type == "histogram":
            configured_bins = int(self.settings.get("bins", 0) or 0)
            bins = configured_bins if configured_bins > 0 else min(20, max(3, int(np.sqrt(len(y_values)))))
            ax.hist(y_values, bins=bins, color=CYAN, edgecolor=BG_AXES, linewidth=0.8, alpha=0.88, label="Frequency")
            if self.settings.get("mean") and stats.get("mean") is not None:
                ax.axvline(stats["mean"], color=EMERALD, linestyle="--", linewidth=1.3, label=f"Mean ({stats['mean']:.2f})")
            ax.set_xlabel(key_label)
            ax.set_ylabel("Frequency")
            self._apply_dark_legend(ax)

        elif self.graph_type == "cumulative_frequency":
            sorted_vals = np.sort(np.asarray(y_values, dtype=float))
            cum_freq = np.arange(1, len(sorted_vals) + 1)
            ax.step(sorted_vals, cum_freq, where="post", color=CYAN, linewidth=2.0, label="Cumulative count")
            ax.fill_between(sorted_vals, cum_freq, step="post", color=CYAN, alpha=0.16)
            ax.set_xlabel(key_label)
            ax.set_ylabel("Cumulative frequency")
            self._apply_dark_legend(ax)

        elif self.graph_type == "pie_chart":
            ax.grid(False)
            grouped: dict[str, list[float]] = {}
            configured_sensor = (self.settings.get("sensor") or "").strip()
            for r in readings:
                if isinstance(r.value, (int, float)) and not isinstance(r.value, bool):
                    group_name = r.device_id if configured_sensor else r.sensor
                    grouped.setdefault(group_name, []).append(abs(float(r.value)))
            labels = list(grouped.keys())
            sizes = [sum(vals) / len(vals) for vals in grouped.values()]
            if not sizes or sum(sizes) <= 0:
                self._render_empty_state("No positive values for pie chart")
                return
            colors = [SLICE_PALETTE[i % len(SLICE_PALETTE)] for i in range(len(sizes))]
            total = sum(sizes)
            legend_labels = [f"{lbl} ({val / total * 100:.1f}%)" for lbl, val in zip(labels, sizes)]
            wedges, _texts, autotexts = ax.pie(
                sizes,
                labels=None,
                autopct=lambda pct: f"{pct:.1f}%" if pct >= 8 else "",
                startangle=90,
                radius=0.88,
                colors=colors,
                pctdistance=0.72,
                wedgeprops={"edgecolor": BG_FIGURE, "linewidth": 1.5, "width": 0.50},
                textprops={"color": "#0b1120", "fontsize": 7.5, "fontweight": "bold"},
            )
            ax.legend(
                wedges,
                legend_labels,
                loc="center left",
                bbox_to_anchor=(0.95, 0.5),
                fontsize=7.5,
                facecolor="#0f172a",
                edgecolor=SPINE_COLOR,
                labelcolor="#e2e8f0",
                framealpha=0.92,
            )
            ax.set_aspect("equal")

        elif self.graph_type == "box_plot":
            grouped_box: dict[str, list[float]] = {}
            for r in readings:
                if isinstance(r.value, (int, float)) and not isinstance(r.value, bool):
                    grouped_box.setdefault(r.sensor, []).append(float(r.value))
            labels = list(grouped_box.keys())
            data = [grouped_box[k] for k in labels]
            bp = ax.boxplot(
                data,
                tick_labels=labels,
                patch_artist=True,
                medianprops={"color": YELLOW_DOT, "linewidth": 1.6},
                whiskerprops={"color": TEXT_COLOR},
                capprops={"color": TEXT_COLOR},
                flierprops={"markerfacecolor": CORAL, "markeredgecolor": CORAL, "markersize": 4},
            )
            for idx, patch in enumerate(bp["boxes"]):
                patch.set_facecolor(SLICE_PALETTE[idx % len(SLICE_PALETTE)])
                patch.set_alpha(0.65)
                patch.set_edgecolor("#e2e8f0")
            ax.set_ylabel("Value")

        self.figure.tight_layout(pad=1.0)
        self.canvas.draw_idle()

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

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        menu = GraphContextMenu(self)
        menu.settings_action.triggered.connect(self.open_settings)
        menu.time_range_action.triggered.connect(self.open_time_range)
        menu.duplicate_action.setVisible(False)
        menu.delete_action.triggered.connect(self._request_delete)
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
            self.settings_changed.emit()
            self.update_readings(self._readings)

    def open_time_range(self) -> None:
        dialog = TimeRangeDialog(self.time_range, self)
        if dialog.exec() == dialog.Accepted:
            self.time_range = dialog.values()
            self.update_readings(self._readings)
