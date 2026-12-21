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
