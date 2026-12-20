"""Create dashboard widget instances from serializable widget models."""

from PySide6.QtWidgets import QWidget

from app.models.dashboard_model import WidgetModel
from app.ui.widgets.alert_widget import AlertWidget
from app.ui.widgets.gauge_widget import GaugeWidget
from app.ui.widgets.numeric_card import NumericCard
from app.ui.widgets.statistics_widget import StatisticsWidget
from app.ui.graphs.graph_widget import GraphWidget


def create_widget(model: WidgetModel) -> QWidget:
    if model.widget_type == "gauge":
        display = model.display
        return GaugeWidget(model.title, float(display.get("minimum", 0)), float(display.get("maximum", 100)))
    if model.widget_type == "numeric_card":
        return NumericCard(model.title)
    if model.widget_type == "statistics":
        return StatisticsWidget(model.title)
    if model.widget_type == "alert":
        return AlertWidget(model.title)
    return GraphWidget(model.title)