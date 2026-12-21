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


def test_sample_dashboard_json_loads_cleanly():
    from pathlib import Path

    from app.storage.json_storage import load_dashboard

    sample_path = Path(__file__).resolve().parents[1] / "dashboards" / "sample_dashboard.json"
    dashboard = load_dashboard(sample_path)
    assert dashboard.name == "Lab Sensors Dashboard"
    assert len(dashboard.widgets) == 4
    assert dashboard.widgets[0].widget_type == "line_graph"
    assert dashboard.widgets[0].data_sources[0]["sensor"] == "temperature"


def test_health_monitoring_dashboard_json_loads_cleanly():
    from pathlib import Path

    from app.storage.json_storage import load_dashboard

    path = Path(__file__).resolve().parents[1] / "dashboards" / "health_monitoring_dashboard.json"
    dashboard = load_dashboard(path)
    assert dashboard.name == "Health Monitoring Dashboard"
    assert len(dashboard.widgets) == 8
    sensors = {w.data_sources[0]["sensor"] for w in dashboard.widgets if w.data_sources}
    assert {"heart_rate", "spo2", "body_temp", "systolic_bp", "resp_rate"} <= sensors


def test_load_dashboard_defaults_missing_schema_version(tmp_path):
    import json
    from datetime import datetime, timezone

    from app.storage.json_storage import load_dashboard

    path = tmp_path / "custom.json"
    now = datetime.now(timezone.utc).isoformat()
    path.write_text(
        json.dumps({
            "dashboard_id": "custom-1",
            "name": "Custom",
            "created_at": now,
            "updated_at": now,
            "widgets": [],
        }),
        encoding="utf-8",
    )
    loaded = load_dashboard(path)
    assert loaded.schema_version == 1
    assert loaded.name == "Custom"