from threading import Event

from app.data_acquisition.simulation_receiver import (
    SCENARIOS,
    SimulationReceiver,
    generate_burst,
    generate_tick_readings,
)


def test_generate_tick_readings_for_all_scenarios():
    for scenario, expected in SCENARIOS.items():
        readings = generate_tick_readings(1, scenario=scenario, device_id="sim-test")
        keys = [r.sensor for r in readings]
        assert keys == [k for k, _ in expected]
        assert all(r.device_id == "sim-test" for r in readings)
        assert all(r.source == "simulation" for r in readings)


def test_generate_burst_creates_ordered_history():
    batch = generate_burst(count=10, scenario="Spike Test", device_id="spike-01")
    assert len(batch) == 10 * len(SCENARIOS["Spike Test"])
    assert batch[0].received_timestamp < batch[-1].received_timestamp


def test_simulation_receiver_starts_emits_and_stops_cleanly():
    got_batch = Event()
    received = []

    def on_readings(batch):
        received.extend(batch)
        got_batch.set()

    sim = SimulationReceiver(on_readings)
    sim.start(interval_seconds=0.1, scenario="Motor & Power", device_id="motor-01")
    assert sim.running is True
    assert got_batch.wait(timeout=2.0)
    assert {r.sensor for r in received} == {k for k, _ in SCENARIOS["Motor & Power"]}
    sim.stop()
    assert sim.running is False


def test_health_monitoring_values_stay_in_physiological_ranges():
    batch = generate_burst(count=30, scenario="Health Monitoring", device_id="patient-01")
    by_key: dict[str, list[float]] = {}
    for reading in batch:
        by_key.setdefault(reading.sensor, []).append(float(reading.value))

    assert set(by_key.keys()) == {
        "heart_rate",
        "spo2",
        "body_temp",
        "systolic_bp",
        "diastolic_bp",
        "resp_rate",
    }
    assert all(48.0 <= v <= 165.0 for v in by_key["heart_rate"])
    assert all(89.0 <= v <= 100.0 for v in by_key["spo2"])
    assert all(35.5 <= v <= 40.2 for v in by_key["body_temp"])
    assert all(90.0 <= v <= 175.0 for v in by_key["systolic_bp"])
    assert all(55.0 <= v <= 115.0 for v in by_key["diastolic_bp"])
    assert all(9.0 <= v <= 32.0 for v in by_key["resp_rate"])
