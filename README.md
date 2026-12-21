# IoT Dashboard Builder

A local-first PySide6 dashboard creator for ESP32 sensor data, with configurable charts, CSV/JSON import and export, SQLite storage, and optional MongoDB synchronisation.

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

- Blank dashboard canvas; add and configure chart components from the sidebar or Dashboard menu
- Resize dashboard components by dragging any corner handle
- Line, scatter, bar, pie, histogram, and cumulative-frequency charts
- Graph settings for data sources, axes, time ranges, statistics, and rate-of-change overlays
- Serial-port JSON/JSON-lines ingestion
- Flask Wi-Fi HTTP receiver at `http://127.0.0.1:8765/api/readings`
- BLE notifications through a configured device address and characteristic UUID
- SQLite local persistence
- Numeric, gauge, statistics, and alert widgets
- Dashboard JSON save/load
- CSV export and verified CSV archiving
- Optional MongoDB upload/synchronisation using OS keyring credentials

The simulator is not exposed in the current dashboard-builder UI. MongoDB Atlas
connections use a MongoDB connection URI rather than an Atlas API key; the URI
is stored using the operating-system keyring.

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
