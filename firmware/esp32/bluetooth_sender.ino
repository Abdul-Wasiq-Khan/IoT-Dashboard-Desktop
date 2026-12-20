#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include "sensor_config.h"

#define SERVICE_UUID        "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
#define CHARACTERISTIC_UUID "beb5483e-36e1-4688-b7f5-ea07361b26a8"

BLECharacteristic* characteristic;

void setup() {
  BLEDevice::init(DEVICE_ID);
  BLEServer* server = BLEDevice::createServer();
  BLEService* service = server->createService(SERVICE_UUID);
  characteristic = service->createCharacteristic(
    CHARACTERISTIC_UUID,
    BLECharacteristic::PROPERTY_NOTIFY
  );
  service->start();
  BLEAdvertising* advertising = server->getAdvertising();
  advertising->addServiceUUID(SERVICE_UUID);
  advertising->start();
}

void loop() {
  if (BLEDevice::getInitialized()) {
    char message[160];
    snprintf(
      message,
      sizeof(message),
      "{\"device_id\":\"%s\",\"sensor\":\"temperature\",\"value\":%.2f,\"unit\":\"C\",\"sequence\":%lu}",
      DEVICE_ID,
      readTemperatureC(),
      millis() / SAMPLE_INTERVAL_MS
    );
    characteristic->setValue((uint8_t*)message, strlen(message));
    characteristic->notify();
  }
  delay(SAMPLE_INTERVAL_MS);
}
