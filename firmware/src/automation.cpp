#include "automation.h"

#include <stddef.h>

namespace agri {

HysteresisResult applyHysteresis(float value, bool valid, bool currentState,
                                float activateThreshold, float deactivateThreshold,
                                bool activateWhenLow) {
  if (!valid) return {false, currentState};
  bool state = currentState;
  if (activateWhenLow) {
    if (value <= activateThreshold) state = true;
    else if (value >= deactivateThreshold) state = false;
  } else {
    if (value >= activateThreshold) state = true;
    else if (value <= deactivateThreshold) state = false;
  }
  return {state, state != currentState};
}

PumpSafetyOutput applyPumpSafety(const PumpSafetyInput& input) {
  PumpSafetyOutput out{false, false, PumpBlockReason::None};

  // A running pump is stopped when it has exceeded its maximum runtime.
  if (input.alreadyOn &&
      static_cast<uint32_t>(input.nowMs - input.pumpOnSinceMs) >= input.maxRuntimeMs) {
    out.pumpOn = false;
    out.overrun = true;
    out.blockedReason = PumpBlockReason::MaxRuntime;
    return out;
  }

  if (!input.desiredOn) {
    return out;
  }
  if (!input.soilValid) {
    out.blockedReason = PumpBlockReason::InvalidSoil;
    return out;
  }
  if (!input.tankOk) {
    out.blockedReason = PumpBlockReason::TankEmpty;
    return out;
  }
  // Cooldown only blocks starting a pump, never interrupts one already on.
  if (!input.alreadyOn &&
      static_cast<int32_t>(input.nowMs - input.cooldownUntilMs) < 0) {
    out.blockedReason = PumpBlockReason::Cooldown;
    return out;
  }
  out.pumpOn = true;
  return out;
}

const char* pumpBlockReasonText(PumpBlockReason reason) {
  switch (reason) {
    case PumpBlockReason::InvalidSoil:
      return "soil reading invalid";
    case PumpBlockReason::TankEmpty:
      return "tank level too low";
    case PumpBlockReason::Cooldown:
      return "pump cooldown active";
    case PumpBlockReason::MaxRuntime:
      return "maximum pump runtime exceeded";
    case PumpBlockReason::None:
    default:
      return "ok";
  }
}

AutomationOutput evaluateAutomation(const AutomationInput& input,
                                    const AutomationConfig& config,
                                    const ActuatorStates& current) {
  AutomationOutput out;
  out.pumpOverrun = false;
  out.pumpBlockedReason = PumpBlockReason::None;

  if (input.emergencyStop) {
    out.actuators = ActuatorStates{false, false, false};
    return out;
  }

  if (input.manualMode) {
    // Manual command wins over automatic thresholds, but pump safety limits
    // (invalid soil, tank, max runtime) are always enforced.
    out.actuators.fan = input.manualStates.fan;
    out.actuators.growLight = input.manualStates.growLight;
  } else {
    out.actuators.fan =
        applyHysteresis(input.temperature, input.temperatureValid, current.fan,
                        config.tempOnThreshold, config.tempOffThreshold, false)
            .state;
    out.actuators.growLight =
        applyHysteresis(input.lightLux, input.lightValid, current.growLight,
                        config.lightOnThreshold, config.lightOffThreshold, true)
            .state;
  }

  bool desiredPump;
  if (input.manualMode) {
    desiredPump = input.manualStates.pump;
  } else {
    desiredPump =
        applyHysteresis(input.soilMoisture, input.soilValid, current.pump,
                        config.soilOnThreshold, config.soilOffThreshold, true)
            .state;
  }

  PumpSafetyInput safety;
  safety.desiredOn = desiredPump;
  safety.soilValid = input.soilValid;
  safety.tankOk = input.tankOk;
  safety.alreadyOn = current.pump;
  safety.nowMs = input.nowMs;
  safety.pumpOnSinceMs = input.pumpOnSinceMs;
  safety.cooldownUntilMs = input.cooldownUntilMs;
  safety.maxRuntimeMs = config.pumpMaxRuntimeMs;

  const PumpSafetyOutput pump = applyPumpSafety(safety);
  out.actuators.pump = pump.pumpOn;
  out.pumpOverrun = pump.overrun;
  out.pumpBlockedReason = pump.blockedReason;
  return out;
}

}  // namespace agri
