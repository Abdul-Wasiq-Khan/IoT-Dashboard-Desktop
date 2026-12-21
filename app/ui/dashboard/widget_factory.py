"""Create dashboard widget instances from serializable widget models."""

from PySide6.QtWidgets import QWidget

from app.models.dashboard_model import WidgetModel
from app.ui.widgets.alert_widget import AlertWidget
from app.ui.widgets.gauge_widget import GaugeWidget
from app.ui.widgets.numeric_card import NumericCard
from app.ui.widgets.statistics_widget import StatisticsWidget
from app.ui.graphs.graph_widget import GraphWidget


def create_widget(model: WidgetModel) -> QWidget:
    if model.widget_type in GraphWidget.CHART_TYPES:
        widget = GraphWidget(model.title, model.widget_type)
        widget.setProperty("widget_type", model.widget_type)
        return widget
    if model.widget_type == "gauge":
        display = model.display
        widget = GaugeWidget(model.title, float(display.get("minimum", 0)), float(display.get("maximum", 100)))
        widget.setProperty("widget_type", model.widget_type)
        return widget
    if model.widget_type == "numeric_card":
        widget = NumericCard(model.title)
        widget.setProperty("widget_type", model.widget_type)
        return widget
    if model.widget_type == "statistics":
        widget = StatisticsWidget(model.title)
        widget.setProperty("widget_type", model.widget_type)
        return widget
    if model.widget_type == "alert":
        widget = AlertWidget(model.title)
        widget.setProperty("widget_type", model.widget_type)
        return widget
    widget = GraphWidget(model.title, "line_graph")
    widget.setProperty("widget_type", "line_graph")
    return widget
