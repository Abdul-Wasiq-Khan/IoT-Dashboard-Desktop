from app.ui.dashboard.dashboard_canvas import DashboardCanvas
from app.ui.dashboard.layout_manager import restore_geometry, widget_geometry
from app.ui.widgets.numeric_card import NumericCard


def test_dashboard_canvas_add_and_restore_geometry(qtbot):
    canvas = DashboardCanvas()
    qtbot.addWidget(canvas)
    card = NumericCard("Temperature")
    canvas.add_widget(card)
    assert len(canvas.frames) == 1
    frame = canvas.frames[0]
    restore_geometry(frame, {"x": 12, "y": 20, "width": 320, "height": 180})
    geometry = widget_geometry(frame)
    assert geometry["width"] == 320
    assert geometry["height"] == 180