"""Reusable connection dialog for acquisition transports."""

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit


class ConnectionDialog(QDialog):
    def __init__(self, title: str, fields: dict[str, str], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.fields: dict[str, QLineEdit] = {}
        layout = QFormLayout(self)
        for label, default in fields.items():
            field = QLineEdit(default)
            self.fields[label] = field
            layout.addRow(label, field)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict[str, str]:
        return {label: field.text().strip() for label, field in self.fields.items()}