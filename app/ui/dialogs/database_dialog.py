"""Dialog for configuring an optional MongoDB deployment."""

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
)


class DatabaseDialog(QDialog):
    def __init__(self, uri: str = "", database_name: str = "iot_dashboard", parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("MongoDB Connection")
        layout = QFormLayout(self)
        self.uri = QLineEdit()
        self.uri.setEchoMode(QLineEdit.Password)
        self.uri.setText(uri)
        self.database_name = QLineEdit(database_name)
        self.sync_mode = QComboBox()
        self.sync_mode.addItems(["Upload once", "Auto update"])
        layout.addRow("MongoDB URI", self.uri)
        layout.addRow("Database", self.database_name)
        layout.addRow("Synchronisation", self.sync_mode)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> tuple[str, str]:
        return self.uri.text().strip(), self.database_name.text().strip()

    def sync_mode_value(self) -> str:
        return self.sync_mode.currentText()