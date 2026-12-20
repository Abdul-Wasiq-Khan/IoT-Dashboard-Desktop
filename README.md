# IoT Dashboard Builder

A local-first PySide6 desktop application for live sensor readings, dashboards, CSV/JSON import and export, SQLite storage, ESP32 acquisition, optional MongoDB synchronisation, and simulation.

## Requirements

- Windows 10/11
- Python 3.10 or newer

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

## Features

- Simulator for temperature and humidity
- Serial-port JSON/JSON-lines ingestion
- Flask Wi-Fi HTTP receiver at `http://127.0.0.1:8765/api/readings`
- BLE notifications through a configured device address and characteristic UUID
- SQLite local persistence
- Live line graph and numeric, gauge, statistics, and alert widgets
- Dashboard JSON save/load
- CSV export and verified CSV archiving
- Optional MongoDB upload/synchronisation using OS keyring credentials

## ESP32 Firmware

Use the examples in `firmware/esp32/`:

- `main.ino`: serial output
- `wifi_sender.ino`: HTTP POST
- `bluetooth_sender.ino`: BLE notification

Update Wi-Fi credentials and the Wi-Fi dashboard address in `wifi_sender.ino`.

## Wi-Fi Message Format

```json
{
  "device_id": "esp32-01",
  "sensor": "temperature",
  "value": 27.4,
  "unit": "C",
  "timestamp": "2026-12-21T02:45:10Z"
}
```

Batch envelopes are supported:

```json
{
  "device_id": "esp32-01",
  "readings": [
    {"sensor": "temperature", "value": 27.4},
    {"sensor": "humidity", "value": 58.2}
  ]
}
```

## Tests

```powershell
python -m pytest -q
```

## Package

```powershell
python -m pip install pyinstaller
pyinstaller iot_dashboard.spec
```

The executable is written to `dist/IoT Dashboard Builder.exe`.
