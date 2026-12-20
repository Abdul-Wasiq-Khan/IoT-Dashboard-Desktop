"""Graph context menu."""

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QWidget


class GraphContextMenu(QMenu):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.settings_action = QAction("Graph settings...", self)
        self.time_range_action = QAction("Select time range...", self)
        self.duplicate_action = QAction("Duplicate", self)
        self.delete_action = QAction("Delete", self)
        self.addAction(self.settings_action)
        self.addAction(self.time_range_action)
        self.addSeparator()
        self.addAction(self.duplicate_action)
        self.addAction(self.delete_action)