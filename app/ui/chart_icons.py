"""Crisp minimal vector icons for the left builder menu chart buttons."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


_CYAN = QColor("#5fd3e6")
_VIOLET = QColor("#a78bfa")
_EMERALD = QColor("#34d399")
_AMBER = QColor("#fbbf24")
_CORAL = QColor("#fb7185")


def chart_icon(chart_type: str, size: int = 20) -> QIcon:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(_CYAN, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)

    s = float(size)
    if chart_type == "line_graph":
        path = QPainterPath()
        path.moveTo(s * 0.10, s * 0.78)
        path.lineTo(s * 0.35, s * 0.45)
        path.lineTo(s * 0.62, s * 0.62)
        path.lineTo(s * 0.88, s * 0.22)
        p.drawPath(path)
        p.setBrush(_AMBER)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(s * 0.88, s * 0.22), 2.3, 2.3)

    elif chart_type == "scatter_plot":
        p.setPen(Qt.NoPen)
        p.setBrush(_CYAN)
        for px, py in [(0.20, 0.72), (0.35, 0.42), (0.50, 0.60), (0.68, 0.34), (0.82, 0.25)]:
            p.drawEllipse(QPointF(s * px, s * py), 2.1, 2.1)

    elif chart_type == "bar_chart":
        p.setPen(Qt.NoPen)
        p.setBrush(_CYAN)
        for x, h in [(0.12, 0.40), (0.36, 0.68), (0.60, 0.52), (0.80, 0.80)]:
            p.drawRoundedRect(QRectF(s * x, s * (0.90 - h), s * 0.15, s * h), 1.5, 1.5)

    elif chart_type == "pie_chart":
        rect = QRectF(s * 0.12, s * 0.12, s * 0.76, s * 0.76)
        p.setPen(Qt.NoPen)
        p.setBrush(_CYAN)
        p.drawPie(rect, 90 * 16, 195 * 16)
        p.setBrush(_VIOLET)
        p.drawPie(rect, 285 * 16, 100 * 16)
        p.setBrush(_EMERALD)
        p.drawPie(rect, 25 * 16, 65 * 16)
        p.setBrush(QColor("#10192b"))
        p.drawEllipse(QRectF(s * 0.32, s * 0.32, s * 0.36, s * 0.36))

    elif chart_type == "histogram":
        p.setPen(QPen(QColor("#10192b"), 0.8))
        p.setBrush(_CYAN)
        for x, h in [(0.10, 0.24), (0.26, 0.52), (0.42, 0.78), (0.58, 0.60), (0.74, 0.32)]:
            p.drawRect(QRectF(s * x, s * (0.88 - h), s * 0.16, s * h))

    elif chart_type == "cumulative_frequency":
        path = QPainterPath()
        path.moveTo(s * 0.10, s * 0.84)
        path.lineTo(s * 0.28, s * 0.84)
        path.lineTo(s * 0.28, s * 0.64)
        path.lineTo(s * 0.50, s * 0.64)
        path.lineTo(s * 0.50, s * 0.40)
        path.lineTo(s * 0.72, s * 0.40)
        path.lineTo(s * 0.72, s * 0.20)
        path.lineTo(s * 0.90, s * 0.20)
        p.drawPath(path)

    elif chart_type == "area_chart":
        path = QPainterPath()
        path.moveTo(s * 0.10, s * 0.84)
        path.lineTo(s * 0.10, s * 0.64)
        path.lineTo(s * 0.36, s * 0.42)
        path.lineTo(s * 0.62, s * 0.54)
        path.lineTo(s * 0.90, s * 0.22)
        path.lineTo(s * 0.90, s * 0.84)
        path.closeSubpath()
        p.fillPath(path, QColor(95, 211, 230, 80))
        line = QPainterPath()
        line.moveTo(s * 0.10, s * 0.64)
        line.lineTo(s * 0.36, s * 0.42)
        line.lineTo(s * 0.62, s * 0.54)
        line.lineTo(s * 0.90, s * 0.22)
        p.drawPath(line)

    elif chart_type == "box_plot":
        p.drawLine(QPointF(s * 0.50, s * 0.12), QPointF(s * 0.50, s * 0.88))
        p.setBrush(QColor(95, 211, 230, 120))
        p.drawRect(QRectF(s * 0.26, s * 0.32, s * 0.48, s * 0.36))
        p.setPen(QPen(_AMBER, 1.8))
        p.drawLine(QPointF(s * 0.26, s * 0.50), QPointF(s * 0.74, s * 0.50))

    p.end()
    return QIcon(pm)
