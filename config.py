"""Application configuration and platform data locations."""

from pathlib import Path

from platformdirs import user_data_dir


APP_NAME = "IoTDashboardBuilder"
APP_AUTHOR = "IoT Dashboard"


def data_directory() -> Path:
    path = Path(user_data_dir(APP_NAME, APP_AUTHOR))
    path.mkdir(parents=True, exist_ok=True)
    return path


def database_path() -> Path:
    return data_directory() / "iot_dashboard.sqlite3"