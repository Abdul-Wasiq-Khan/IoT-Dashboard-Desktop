"""Grid dashboard canvas with draggable, resizable widget frames."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QScrollArea,
    QSizeGrip,
    QVBoxLayout,
    QWidget,
)


class DashboardFrame(QFrame):
    """A movable, resizable container for a dashboard widget."""

    def __init__(self, widget: QWidget) -> None:
        super().__init__()
        self.setFrameShape(QFrame.Panel)
        self.setFrameShadow(QFrame.Raised)
        self.setMinimumSize(220, 140)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(widget)
        grip = QSizeGrip(self)
        layout.addWidget(grip, 0, Qt.AlignBottom | Qt.AlignRight)
        self._drag_position = None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_position is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_position)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_position = None
        super().mouseReleaseEvent(event)


class DashboardCanvas(QScrollArea):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.container = QWidget()
        self.layout = QGridLayout(self.container)
        self.layout.setSpacing(10)
        self.frames: list[DashboardFrame] = []
        self.setWidget(self.container)

    def add_widget(self, widget: QWidget) -> None:
        frame = DashboardFrame(widget)
        index = len(self.frames)
        row, column = divmod(index, 2)
        self.layout.addWidget(frame, row, column)
        self.frames.append(frame)

    def clear(self) -> None:
        for frame in self.frames:
            frame.deleteLater()
        self.frames.clear()