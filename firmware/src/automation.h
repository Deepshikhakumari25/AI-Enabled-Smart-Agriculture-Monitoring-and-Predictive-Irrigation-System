#pragma once

#include <stdint.h>

// Pure local-failsafe automation logic for the ESP32 node.
// No Arduino dependencies: compiled for ESP32 and native unit tests.
namespace agri {

struct AutomationConfig {
  float soilOnThreshold = 30.0f;
  float soilOffThreshold = 65.0f;
  float tempOnThreshold = 32.0f;
  float tempOffThreshold = 28.0f;
  float lightOnThreshold = 300.0f;
  float lightOffThreshold = 500.0f;
  uint32_t pumpMaxRuntimeMs = 300000UL;
  uint32_t pumpCooldownMs = 120000UL;
  bool tankMonitoringEnabled = false;
  float tankMinLevelPercent = 10.0f;
};

struct HysteresisResult {
  bool state;
  bool changed;
};

// Generic hysteresis with an explicit dead-band between the activate and
// deactivate thresholds. When activateWhenLow is true the actuator turns on
// below activateThreshold (e.g. irrigation for dry soil) and off above
// deactivateThreshold. Invalid readings always deactivate.
HysteresisResult applyHysteresis(float value, bool valid, bool currentState,
                                float activateThreshold, float deactivateThreshold,
                                bool activateWhenLow);

enum class PumpBlockReason : uint8_t {
  None = 0,
  InvalidSoil,
  TankEmpty,
  Cooldown,
  MaxRuntime,
};

struct PumpSafetyInput {
  bool desiredOn;
  bool soilValid;
  bool tankOk;
  bool alreadyOn;
  uint32_t nowMs;
  uint32_t pumpOnSinceMs;
  uint32_t cooldownUntilMs;
  uint32_t maxRuntimeMs;
};

struct PumpSafetyOutput {
  bool pumpOn;
  bool overrun;
  PumpBlockReason blockedReason;
};

PumpSafetyOutput applyPumpSafety(const PumpSafetyInput& input);

const char* pumpBlockReasonText(PumpBlockReason reason);

struct ActuatorStates {
  bool pump = false;
  bool fan = false;
  bool growLight = false;
};

struct AutomationInput {
  float soilMoisture;
  bool soilValid;
  float temperature;
  bool temperatureValid;
  float lightLux;
  bool lightValid;
  bool tankOk;
  bool emergencyStop;
  bool manualMode;
  ActuatorStates manualStates;
  uint32_t nowMs;
  uint32_t pumpOnSinceMs;
  uint32_t cooldownUntilMs;
};

struct AutomationOutput {
  ActuatorStates actuators;
  bool pumpOverrun;
  PumpBlockReason pumpBlockedReason;
};

AutomationOutput evaluateAutomation(const AutomationInput& input,
                                    const AutomationConfig& config,
                                    const ActuatorStates& current);

}  // namespace agri
