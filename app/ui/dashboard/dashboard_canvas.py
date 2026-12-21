"""Dashboard canvas with movable, corner-resizable dark-themed widget frames."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


class ResizeHandle(QWidget):
    """Small corner handle that resizes its containing dashboard frame."""

    def __init__(self, frame: "DashboardFrame", corner: str) -> None:
        super().__init__(frame)
        self.frame = frame
        self.corner = corner
        self.setObjectName("resizeHandle")
        self.setFixedSize(11, 11)
        self.setCursor(
            Qt.SizeFDiagCursor if corner in {"top_left", "bottom_right"}
            else Qt.SizeBDiagCursor
        )
        self._start_global = None
        self._start_geometry = None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._start_global = event.globalPosition().toPoint()
            self._start_geometry = self.frame.geometry()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._start_global is None or self._start_geometry is None:
            super().mouseMoveEvent(event)
            return
        delta = event.globalPosition().toPoint() - self._start_global
        self.frame.resize_from_corner(self.corner, delta.x(), delta.y(), self._start_geometry)
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._start_global = None
        self._start_geometry = None
        event.accept()


class DashboardFrame(QFrame):
    """A movable, resizable container for a dashboard widget."""

    geometry_changed = Signal()
    clicked = Signal(object)

    def __init__(self, widget: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dashboardWidget")
        self.setProperty("selected", False)
        self.setFrameShape(QFrame.StyledPanel)
        self.setMinimumSize(240, 150)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(widget)
        self._resize_handles = {
            corner: ResizeHandle(self, corner)
            for corner in ("top_left", "top_right", "bottom_left", "bottom_right")
        }
        for handle in self._resize_handles.values():
            handle.show()
            handle.raise_()
        self._drag_position = None

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def resize_from_corner(self, corner: str, dx: int, dy: int, start_geometry) -> None:
        left = start_geometry.left()
        top = start_geometry.top()
        width = start_geometry.width()
        height = start_geometry.height()

        if corner.endswith("left"):
            left += dx
            width -= dx
        else:
            width += dx
        if corner.startswith("top"):
            top += dy
            height -= dy
        else:
            height += dy

        minimum_width = self.minimumWidth()
        minimum_height = self.minimumHeight()
        if width < minimum_width:
            if corner.endswith("left"):
                left -= minimum_width - width
            width = minimum_width
        if height < minimum_height:
            if corner.startswith("top"):
                top -= minimum_height - height
            height = minimum_height
        self.setGeometry(left, top, width, height)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        size = 11
        self._resize_handles["top_left"].move(0, 0)
        self._resize_handles["top_right"].move(self.width() - size, 0)
        self._resize_handles["bottom_left"].move(0, self.height() - size)
        self._resize_handles["bottom_right"].move(self.width() - size, self.height() - size)
        for handle in self._resize_handles.values():
            handle.raise_()
        self.geometry_changed.emit()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.raise_()
            self.clicked.emit(self)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_position is not None and event.buttons() & Qt.LeftButton:
            target = event.globalPosition().toPoint() - self._drag_position
            self.move(max(0, target.x()), max(0, target.y()))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_position = None
        self.geometry_changed.emit()
        super().mouseReleaseEvent(event)


class DashboardCanvas(QScrollArea):
    """Scrollable free-form dashboard builder canvas."""

    frame_selected = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dashboardScroll")
        self.setWidgetResizable(False)
        self.setFrameShape(QFrame.NoFrame)
        self.container = QWidget()
        self.container.setObjectName("dashboardContainer")
        self.container.resize(1000, 680)
        self.container.setStyleSheet("background: #090e1a;")
        self.frames: list[DashboardFrame] = []
        self._selected_frame: DashboardFrame | None = None

        self.empty_label = QLabel(
            "Dashboard Builder Canvas\n\n"
            "1. Connect MongoDB, Wi-Fi, Bluetooth, Serial — or paste JSON / Python dict\n"
            "2. Choose any chart or widget from the left builder menu\n"
            "3. Set each chart's Key name to plot any field from your data",
            self.container,
        )
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setObjectName("emptyDashboard")
        self.empty_label.setWordWrap(True)
        self.empty_label.setGeometry(0, 0, 1000, 680)
        self.empty_label.show()
        self.setWidget(self.container)

    def active_frames(self) -> list[DashboardFrame]:
        alive: list[DashboardFrame] = []
        for frame in self.frames:
            try:
                _ = frame.objectName()
                alive.append(frame)
            except RuntimeError:
                continue
        self.frames = alive
        return self.frames

    def add_widget(self, widget: QWidget) -> None:
        self.active_frames()
        frame = DashboardFrame(widget, self.container)
        index = len(self.frames)
        is_compact = widget.property("widget_type") in {"numeric_card", "gauge", "statistics", "alert"}
        w, h = (300, 185) if is_compact else (520, 360)
        row, column = divmod(index, 2)
        frame.setGeometry(18 + column * 540, 18 + row * 380, w, h)
        frame.geometry_changed.connect(self._fit_container)
        frame.clicked.connect(self.select_frame)
        frame.destroyed.connect(lambda _obj=None, f=frame: self._on_frame_destroyed(f))
        self.frames.append(frame)
        self.empty_label.hide()
        frame.show()
        self.select_frame(frame)
        self._fit_container()

    def _on_frame_destroyed(self, frame: DashboardFrame) -> None:
        try:
            self.frames = [f for f in self.frames if f is not frame]
            if self._selected_frame is frame:
                self._selected_frame = None
            if not self.frames:
                self.empty_label.show()
                self._fit_container()
        except RuntimeError:
            # Canvas is already being torn down during window close
            return

    def select_frame(self, frame: DashboardFrame | None) -> None:
        self._selected_frame = frame
        for f in self.active_frames():
            f.set_selected(f is frame)
        self.frame_selected.emit(frame)

    def auto_arrange(self) -> None:
        """Tile all widgets cleanly in a 2-column grid."""
        frames = self.active_frames()
        avail_w = max(720, self.viewport().width() - 40)
        col_w = max(340, (avail_w - 18) // 2)
        row_y = 18
        for i in range(0, len(frames), 2):
            row_frames = frames[i : i + 2]
            row_h = 0
            for col, frame in enumerate(row_frames):
                child = frame.layout().itemAt(0).widget() if frame.layout() and frame.layout().count() else None
                is_compact = child is not None and child.property("widget_type") in {"numeric_card", "gauge", "statistics", "alert"}
                h = 190 if is_compact else 360
                row_h = max(row_h, h)
                frame.setGeometry(18 + col * (col_w + 18), row_y, col_w, h)
            row_y += row_h + 18
        self._fit_container()

    def clear(self) -> None:
        for frame in self.active_frames():
            frame.deleteLater()
        self.frames.clear()
        self._selected_frame = None
        self.empty_label.show()
        self._fit_container()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_container()

    def _fit_container(self) -> None:
        width = max(920, self.viewport().width())
        height = max(600, self.viewport().height())
        for frame in self.active_frames():
            width = max(width, frame.x() + frame.width() + 24)
            height = max(height, frame.y() + frame.height() + 24)
        self.container.resize(width, height)
        if not self.frames:
            self.empty_label.setGeometry(0, 0, self.viewport().width(), self.viewport().height())
