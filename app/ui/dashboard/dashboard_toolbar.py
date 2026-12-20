"""Toolbar actions for dashboard widget creation."""

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QToolBar


class DashboardToolbar(QToolBar):
    def __init__(self, parent=None) -> None:
        super().__init__("Dashboard", parent)
        self.addWidgetAction = QAction("Add Widget", self)
        self.addAction(self.addWidgetAction)