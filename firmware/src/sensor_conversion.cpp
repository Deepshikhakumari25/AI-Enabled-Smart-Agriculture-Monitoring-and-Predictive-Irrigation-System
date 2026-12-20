#include "sensor_conversion.h"

#include <math.h>

namespace agri {
namespace {
float clampf(float value, float low, float high) {
  if (value < low) return low;
  if (value > high) return high;
  return value;
}
}  // namespace

float soilMoisturePercent(uint16_t adc, uint16_t adcDry, uint16_t adcWet) {
  if (adcDry == adcWet) return 0.0f;
  const float span = static_cast<float>(adcDry) - static_cast<float>(adcWet);
  const float pct = (static_cast<float>(adcDry) - static_cast<float>(adc)) / span * 100.0f;
  return clampf(pct, 0.0f, 100.0f);
}

bool soilAdcLooksValid(uint16_t adc, uint16_t faultLow, uint16_t faultHigh) {
  return adc > faultLow && adc < faultHigh;
}

float estimateLux(uint16_t adc, float vref, float fixedResistorOhms) {
  if (vref <= 0.0f || fixedResistorOhms <= 0.0f) return 0.0f;
  const float voltage = (static_cast<float>(adc) / 4095.0f) * vref;
  // Guard against the rails to keep the divider math finite.
  const float v = clampf(voltage, 0.01f, vref - 0.01f);
  const float ldrOhms = fixedResistorOhms * (vref - v) / v;
  if (ldrOhms <= 1.0f) return 100000.0f;
  // GL5528 characteristic: R = 10k * (10 lux / E)^0.8
  const float lux = 10.0f * powf(10000.0f / ldrOhms, 1.0f / 0.8f);
  return clampf(lux, 0.0f, 100000.0f);
}

bool temperatureValid(float temperatureC) {
  return !isnan(temperatureC) && temperatureC >= -40.0f && temperatureC <= 80.0f;
}

bool humidityValid(float humidityPct) {
  return !isnan(humidityPct) && humidityPct >= 0.0f && humidityPct <= 100.0f;
}

bool dhtReadingValid(float temperatureC, float humidityPct) {
  return temperatureValid(temperatureC) && humidityValid(humidityPct);
}

}  // namespace agri
