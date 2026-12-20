from app.models.sensor_reading import SensorReading
from app.storage.local_database import LocalDatabase


def test_sqlite_round_trip(tmp_path):
    database = LocalDatabase(tmp_path / "test.sqlite3")
    reading = SensorReading(device_id="esp32-01", sensor="temperature", value=25.5, source="simulation")
    assert database.insert_readings([reading]) == 1
    rows = database.query_readings("esp32-01", "temperature")
    assert len(rows) == 1
    assert rows[0].value == 25.5
    database.close()


def test_dashboard_repository_round_trip(tmp_path):
    from datetime import datetime, timezone

    from app.models.dashboard_model import DashboardModel
    from app.storage.dashboard_repository import DashboardRepository

    database = tmp_path / "test.sqlite3"
    database.touch()
    now = datetime.now(timezone.utc)
    repository = DashboardRepository(database)
    dashboard = DashboardModel(
        dashboard_id="dashboard-test",
        name="Test",
        created_at=now,
        updated_at=now,
    )
    repository.save(dashboard)
    loaded = repository.load("dashboard-test")
    assert loaded.name == "Test"
    assert "dashboard-test" in repository.list_dashboards()
    repository.close()