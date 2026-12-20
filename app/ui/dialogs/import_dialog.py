"""Import preview dialog helpers."""

from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout


class ImportDialog(QDialog):
    def __init__(self, summary: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Import Preview")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(summary))