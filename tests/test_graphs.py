from datetime import datetime, timezone

import pytest
from PySide6.QtWidgets import QHBoxLayout, QWidget
from matplotlib.backends.backend_qt import NavigationToolbar2QT

from app.models.sensor_reading import SensorReading
from app.ui.dashboard.dashboard_canvas import DashboardCanvas, DashboardFrame
from app.ui.dashboard.layout_manager import restore_geometry, widget_geometry
from app.ui.graphs.graph_widget import GraphWidget
from app.ui.main_window import _remove_mpl_toolbar
from app.ui.widgets.numeric_card import NumericCard


def test_dashboard_canvas_add_and_restore_geometry(qtbot):
    canvas = DashboardCanvas()
    qtbot.addWidget(canvas)
    card = NumericCard("Temperature")
    canvas.add_widget(card)
    canvas.show()
    qtbot.waitExposed(canvas)
    assert len(canvas.frames) == 1
    assert canvas.frames[0].isVisible()
    frame = canvas.frames[0]
    restore_geometry(frame, {"x": 12, "y": 20, "width": 320, "height": 180})
    geometry = widget_geometry(frame)
    assert geometry["width"] == 320
    assert geometry["height"] == 180


@pytest.mark.parametrize(
    "chart_type",
    [
        "line_graph",
        "scatter_plot",
        "bar_chart",
        "pie_chart",
        "histogram",
        "cumulative_frequency",
        "area_chart",
        "box_plot",
    ],
)
def test_graph_widget_renders_supported_chart_types(qtbot, chart_type):
    graph = GraphWidget(chart_type=chart_type)
    qtbot.addWidget(graph)
    now = datetime.now(timezone.utc)
    graph.update_readings([
        SensorReading(
            device_id="esp32-01",
            sensor="temperature" if index % 2 == 0 else "humidity",
            value=value,
            received_timestamp=now,
            source="import",
            sequence=index,
        )
        for index, value in enumerate([18, 52, 21, 55, 21, 58, 25, 60])
    ])
    assert chart_type.replace("_", " ").title() in graph.summary_label.text()
    assert "Samples: 8" in graph.summary_label.text()


def test_graph_widget_filters_by_typed_key_name(qtbot):
    graph = GraphWidget(chart_type="line_graph")
    qtbot.addWidget(graph)
    now = datetime.now(timezone.utc)
    readings = [
        SensorReading(device_id="esp32-01", sensor="temperature", value=24.0, received_timestamp=now, source="import"),
        SensorReading(device_id="esp32-01", sensor="temperature", value=25.5, received_timestamp=now, source="import"),
        SensorReading(device_id="esp32-01", sensor="humidity", value=60.0, received_timestamp=now, source="import"),
    ]
    graph.update_readings(readings)
    assert "Samples: 3" in graph.summary_label.text()

    graph.key_selector.setCurrentText("temperature")
    assert graph.settings["sensor"] == "temperature"
    assert "Samples: 2" in graph.summary_label.text()
    assert "Key: temperature" in graph.summary_label.text()

    graph.key_selector.setCurrentText("missing_key")
    assert "No numeric data for key 'missing_key'" in graph.summary_label.text()


def test_detaching_graph_toolbar_clears_canvas_reference(qtbot):
    graph = GraphWidget()
    qtbot.addWidget(graph)
    container = QWidget()
    qtbot.addWidget(container)
    layout = QHBoxLayout(container)
    toolbar = NavigationToolbar2QT(graph.canvas, container)
    layout.addWidget(toolbar)

    _remove_mpl_toolbar(toolbar, layout)
    qtbot.wait(1)

    assert graph.canvas.toolbar is None
    graph.figure.clear()


def test_dashboard_frame_resizes_from_all_corners(qtbot):
    container = QWidget()
    qtbot.addWidget(container)
    child = NumericCard("Temperature")
    frame = DashboardFrame(child, container)
    frame.show()
    container.show()
    qtbot.waitExposed(frame)
    assert all(handle.isVisible() for handle in frame._resize_handles.values())
    frame.setGeometry(10, 20, 400, 250)
    initial = frame.geometry()

    frame.resize_from_corner("bottom_right", 40, 30, initial)
    assert frame.width() == 440
    assert frame.height() == 280

    initial = frame.geometry()
    frame.resize_from_corner("top_left", 20, 15, initial)
    assert frame.x() == initial.x() + 20
    assert frame.y() == initial.y() + 15
    assert frame.width() == initial.width() - 20
    assert frame.height() == initial.height() - 15
