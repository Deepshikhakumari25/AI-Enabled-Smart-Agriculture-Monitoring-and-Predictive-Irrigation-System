#pragma once

#include <Arduino.h>
#include <DHT.h>

#include "config.h"

struct SensorSnapshot {
  float temperature = NAN;
  float humidity = NAN;
  float soilMoisture = NAN;
  float lightLux = NAN;
  uint16_t soilAdc = 0;
  uint16_t lightAdc = 0;
  bool temperatureOk = false;
  bool humidityOk = false;
  bool soilOk = false;
  bool lightOk = false;
};

class SensorManager {
 public:
  void begin();
  SensorSnapshot read();

 private:
  DHT dht_{PIN_DHT, DHT22};
  uint16_t readMedianAdc(uint8_t pin, uint8_t samples = 5);
};
