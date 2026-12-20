from app.core.exceptions import ValidationError
from app.data_processing.data_normalizer import normalize_message


def test_normalizes_legacy_single_reading():
    reading = normalize_message(
        {"device": "esp32-01", "sensor": "temperature", "value": 27.4, "ts": 1797831000, "unit": "C"},
        "wifi",
    )[0]
    assert reading.device_id == "esp32-01"
    assert reading.sensor == "temperature"
    assert reading.value == 27.4
    assert reading.source == "wifi"


def test_normalizes_batch():
    readings = normalize_message(
        {
            "device_id": "esp32-01",
            "readings": [
                {"sensor": "temperature", "value": 27.4},
                {"sensor": "humidity", "value": 58.2},
            ],
        },
        "import",
    )
    assert len(readings) == 2


def test_rejects_missing_device():
    try:
        normalize_message({"sensor": "temperature", "value": 20}, "serial")
        assert False
    except ValidationError:
        assert True


def test_batch_inherits_envelope_timestamp():
    readings = normalize_message(
        {
            "device_id": "esp32-01",
            "timestamp": "2026-12-21T02:45:10Z",
            "readings": [{"sensor": "temperature", "value": 27.4}],
        },
        "wifi",
    )
    assert readings[0].device_timestamp is not None