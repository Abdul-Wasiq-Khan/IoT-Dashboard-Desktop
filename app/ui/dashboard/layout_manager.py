"""Helpers for serializing dashboard canvas geometry."""

from PySide6.QtWidgets import QWidget


def widget_geometry(widget: QWidget) -> dict[str, int]:
    geometry = widget.geometry()
    return {
        "x": geometry.x(),
        "y": geometry.y(),
        "width": geometry.width(),
        "height": geometry.height(),
    }


def restore_geometry(widget: QWidget, geometry: dict[str, int]) -> None:
    widget.setGeometry(
        int(geometry.get("x", 0)),
        int(geometry.get("y", 0)),
        int(geometry.get("width", 600)),
        int(geometry.get("height", 350)),
    )