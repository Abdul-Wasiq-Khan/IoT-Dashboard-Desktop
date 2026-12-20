#include <WiFi.h>
#include <HTTPClient.h>
#include "sensor_config.h"

const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* DASHBOARD_URL = "http://192.168.1.100:8765/api/readings";

void setup() {
  Serial.begin(SERIAL_BAUD);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
  }
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(DASHBOARD_URL);
    http.addHeader("Content-Type", "application/json");
    String body = String("{\"device_id\":\"") + DEVICE_ID +
      "\",\"sensor\":\"temperature\",\"value\":" +
      String(readTemperatureC(), 2) + ",\"unit\":\"C\"}";
    http.POST(body);
    http.end();
  }
  delay(SAMPLE_INTERVAL_MS);
}
