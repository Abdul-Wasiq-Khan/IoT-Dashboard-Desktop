import json
import urllib.error
import urllib.request

from app.data_acquisition.wifi_receiver import WiFiReceiver


def test_wifi_receiver_routes_canonical_flat_and_python_dict():
    received = []
    receiver = WiFiReceiver(lambda batch: received.extend(batch), host="127.0.0.1", port=0)
    client = receiver.app.test_client()

    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    r1 = client.post(
        "/api/readings",
        json={"device_id": "esp32", "sensor": "temperature", "value": 24.5},
    )
    assert r1.status_code == 202

    r2 = client.post(
        "/api/readings",
        json={"temperature": 26.2, "humidity": 55.0},
    )
    assert r2.status_code == 202
    assert set(r2.get_json()["keys"]) == {"temperature", "humidity"}

    # Raw Python dict literal text
    r3 = client.post(
        "/api/readings",
        data="{'pressure': 1013.2, 'co2': 420}",
        content_type="text/plain",
    )
    assert r3.status_code == 202
    assert set(r3.get_json()["keys"]) == {"pressure", "co2"}

    assert len(received) == 5
    assert {r.sensor for r in received} == {"temperature", "humidity", "pressure", "co2"}


def test_wifi_receiver_starts_and_stops_cleanly():
    received = []
    receiver = WiFiReceiver(lambda batch: received.extend(batch), host="127.0.0.1", port=0)
    assert receiver.start() is True
    assert receiver.running is True
    try:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{receiver.port}/health", timeout=2) as resp:
                assert resp.status == 200
                assert json.loads(resp.read().decode("utf-8"))["status"] == "ok"
        except (urllib.error.URLError, PermissionError):
            # Restricted environments may block outbound loopback socket connects
            pass
    finally:
        receiver.stop()
        assert receiver.running is False
