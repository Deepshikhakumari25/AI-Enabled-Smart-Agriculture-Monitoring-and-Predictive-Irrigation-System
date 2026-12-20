#include "sensors.h"

#include <algorithm>

#include "config.h"
#include "sensor_conversion.h"

void SensorManager::begin() {
  pinMode(PIN_SOIL_MOISTURE, INPUT);
  pinMode(PIN_LDR, INPUT);
  analogReadResolution(12);
  dht_.begin();
}

uint16_t SensorManager::readMedianAdc(uint8_t pin, uint8_t samples) {
  uint16_t values[9];
  if (samples > 9) samples = 9;
  for (uint8_t i = 0; i < samples; ++i) {
    values[i] = static_cast<uint16_t>(analogRead(pin));
    delayMicroseconds(800);
  }
  std::sort(values, values + samples);
  return values[samples / 2];
}

SensorSnapshot SensorManager::read() {
  SensorSnapshot snapshot;

  // Soil moisture -------------------------------------------------------
  snapshot.soilAdc = readMedianAdc(PIN_SOIL_MOISTURE);
  if (agri::soilAdcLooksValid(snapshot.soilAdc, SOIL_ADC_FAULT_LOW, SOIL_ADC_FAULT_HIGH)) {
    snapshot.soilMoisture =
        agri::soilMoisturePercent(snapshot.soilAdc, SOIL_ADC_DRY, SOIL_ADC_WET);
    snapshot.soilOk = true;
  }

  // Light ---------------------------------------------------------------
  snapshot.lightAdc = readMedianAdc(PIN_LDR);
  if (snapshot.lightAdc > 5) {
    snapshot.lightLux =
        agri::estimateLux(snapshot.lightAdc, LDR_ADC_REFERENCE, LDR_FIXED_RESISTOR_OHMS);
    snapshot.lightOk = true;
  }

  // DHT22 ---------------------------------------------------------------
  // The DHT22 needs ~2 s between reads; the main loop calls read() every 5 s.
  float temperature = dht_.readTemperature();
  float humidity = dht_.readHumidity();
  if (agri::temperatureValid(temperature)) {
    snapshot.temperature = temperature;
    snapshot.temperatureOk = true;
  }
  if (agri::humidityValid(humidity)) {
    snapshot.humidity = humidity;
    snapshot.humidityOk = true;
  }

  return snapshot;
}
