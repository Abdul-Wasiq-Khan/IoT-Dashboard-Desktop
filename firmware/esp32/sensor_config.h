#pragma once

#define DEVICE_ID "esp32-01"
#define SERIAL_BAUD 115200
#define SAMPLE_INTERVAL_MS 1000

inline float readTemperatureC() {
  return 24.0f + (millis() % 3000) / 1000.0f;
}
