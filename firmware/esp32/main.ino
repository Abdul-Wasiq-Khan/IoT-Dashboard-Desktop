#include "sensor_config.h"

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(LED_BUILTIN, OUTPUT);
}

void loop() {
  float temperature = readTemperatureC();
  unsigned long sequence = millis() / SAMPLE_INTERVAL_MS;
  Serial.printf(
    "{\"device_id\":\"%s\",\"readings\":["
    "{\"sensor\":\"temperature\",\"value\":%.2f,\"unit\":\"C\",\"sequence\":%lu,\"timestamp\":%lu}]}\n",
    DEVICE_ID,
    temperature,
    sequence,
    millis()
  );
  digitalWrite(LED_BUILTIN, sequence % 2);
  delay(SAMPLE_INTERVAL_MS);
}
