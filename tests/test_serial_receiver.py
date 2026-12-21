from threading import Event

from app.data_acquisition.serial_receiver import SerialReceiver


def test_serial_receiver_reports_error_for_missing_port():
    done = Event()
    states = []

    def on_state(connected: bool, message: str) -> None:
        states.append((connected, message))
        done.set()

    receiver = SerialReceiver(lambda _r: None, state_callback=on_state)
    receiver.start("COM_DOES_NOT_EXIST_999", baud=115200)
    assert done.wait(timeout=3.0)
    assert states[0][0] is False
    assert "error" in states[0][1].lower()
    receiver.stop()
