from app.data_acquisition.bluetooth_receiver import decode_ble_buffer


def test_decode_ble_buffer_reassembles_split_packets():
    readings, buf = decode_ble_buffer("", b'{"device_id":"esp32","temp', "AA:BB")
    assert readings == []
    readings, buf = decode_ble_buffer(buf, b'erature":25.2,"humidity":61}\n', "AA:BB")
    assert buf == ""
    assert {r.sensor: r.value for r in readings} == {"temperature": 25.2, "humidity": 61}


def test_decode_ble_buffer_accepts_standalone_json_without_newline():
    readings, buf = decode_ble_buffer("", b'{"sensor":"voltage","value":3.3}', "AA:BB")
    assert buf == ""
    assert len(readings) == 1
    assert readings[0].sensor == "voltage"
    assert readings[0].value == 3.3
