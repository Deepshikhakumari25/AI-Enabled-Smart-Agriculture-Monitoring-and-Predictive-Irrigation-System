#pragma once

#include <stdint.h>

// Pure sensor conversion / validation helpers.
// No Arduino dependencies: compiled both for ESP32 and for native unit tests.
namespace agri {

// Capacitive soil moisture sensor: dry air reads a HIGH ADC value, water a LOW
// one. Returns a clamped 0..100 percentage.
float soilMoisturePercent(uint16_t adc, uint16_t adcDry, uint16_t adcWet);

// ADC values close to the rails usually mean an open or shorted sensor.
bool soilAdcLooksValid(uint16_t adc, uint16_t faultLow, uint16_t faultHigh);

// Approximate lux from an LDR voltage-divider module (GL5528-like curve).
// This is a rough estimate and must be calibrated against a reference meter.
float estimateLux(uint16_t adc, float vref, float fixedResistorOhms);

// Basic plausibility checks for a DHT22 reading.
bool temperatureValid(float temperatureC);
bool humidityValid(float humidityPct);
bool dhtReadingValid(float temperatureC, float humidityPct);

}  // namespace agri
