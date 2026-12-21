from app.core.exceptions import ValidationError
from app.data_processing.data_normalizer import normalize_message, parse_payload_text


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


def test_parses_python_dict_literal_and_flattens_nested_keys():
    payload = parse_payload_text("{'temperature': 25.4, 'humidity': 58, 'battery': {'voltage': 3.92}}")
    readings = normalize_message(
        payload,
        "import",
        allow_default_device=True,
        default_device_id="lab-01",
        allow_flat_dict=True,
    )
    by_key = {r.sensor: r.value for r in readings}
    assert by_key == {"temperature": 25.4, "humidity": 58, "battery.voltage": 3.92}


def test_normalizes_list_of_flat_dicts():
    payload = [
        {"temperature": 22.0, "pressure": 1012.5},
        {"temperature": 23.1, "pressure": 1013.0},
    ]
    readings = normalize_message(
        payload,
        "import",
        allow_default_device=True,
        default_device_id="batch-01",
        allow_flat_dict=True,
    )
    assert len(readings) == 4
    assert {r.sensor for r in readings} == {"temperature", "pressure"}
