#include <unity.h>

#include "automation.h"
#include "sensor_conversion.h"

using namespace agri;

void setUp() {}
void tearDown() {}

// ---------------------------------------------------------------------------
// Sensor conversion
// ---------------------------------------------------------------------------
void test_soil_moisture_mapping() {
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, soilMoisturePercent(3200, 3200, 1200));
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 100.0f, soilMoisturePercent(1200, 3200, 1200));
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 50.0f, soilMoisturePercent(2200, 3200, 1200));
}

void test_soil_moisture_clamped() {
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, soilMoisturePercent(4095, 3200, 1200));
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 100.0f, soilMoisturePercent(0, 3200, 1200));
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, soilMoisturePercent(2000, 2000, 2000));
}

void test_soil_adc_validity() {
  TEST_ASSERT_FALSE(soilAdcLooksValid(0, 60, 4080));
  TEST_ASSERT_FALSE(soilAdcLooksValid(4095, 60, 4080));
  TEST_ASSERT_TRUE(soilAdcLooksValid(2200, 60, 4080));
}

void test_lux_estimate_monotonic() {
  const float bright = estimateLux(500, 3.3f, 10000.0f);
  const float dim = estimateLux(2500, 3.3f, 10000.0f);
  const float dark = estimateLux(4000, 3.3f, 10000.0f);
  TEST_ASSERT_TRUE(bright > dim);
  TEST_ASSERT_TRUE(dim > dark);
  TEST_ASSERT_TRUE(dark >= 0.0f);
}

void test_dht_validation() {
  TEST_ASSERT_TRUE(dhtReadingValid(25.0f, 60.0f));
  TEST_ASSERT_FALSE(dhtReadingValid(NAN, 60.0f));
  TEST_ASSERT_FALSE(dhtReadingValid(25.0f, 120.0f));
  TEST_ASSERT_FALSE(dhtReadingValid(120.0f, 60.0f));
}

// ---------------------------------------------------------------------------
// Hysteresis
// ---------------------------------------------------------------------------
void test_hysteresis_low_activates() {
  HysteresisResult r = applyHysteresis(25.0f, true, false, 30.0f, 65.0f, true);
  TEST_ASSERT_TRUE(r.state);
  TEST_ASSERT_TRUE(r.changed);
}

void test_hysteresis_deadband_keeps_state() {
  HysteresisResult on = applyHysteresis(45.0f, true, true, 30.0f, 65.0f, true);
  TEST_ASSERT_TRUE(on.state);
  TEST_ASSERT_FALSE(on.changed);
  HysteresisResult off = applyHysteresis(45.0f, true, false, 30.0f, 65.0f, true);
  TEST_ASSERT_FALSE(off.state);
}

void test_hysteresis_high_deactivates() {
  HysteresisResult r = applyHysteresis(70.0f, true, true, 30.0f, 65.0f, true);
  TEST_ASSERT_FALSE(r.state);
  TEST_ASSERT_TRUE(r.changed);
}

void test_hysteresis_high_side_for_temperature() {
  HysteresisResult on = applyHysteresis(33.0f, true, false, 32.0f, 28.0f, false);
  TEST_ASSERT_TRUE(on.state);
  HysteresisResult hold = applyHysteresis(30.0f, true, true, 32.0f, 28.0f, false);
  TEST_ASSERT_TRUE(hold.state);
  HysteresisResult off = applyHysteresis(27.0f, true, true, 32.0f, 28.0f, false);
  TEST_ASSERT_FALSE(off.state);
}

void test_hysteresis_invalid_forces_off() {
  HysteresisResult r = applyHysteresis(NAN, false, true, 30.0f, 65.0f, true);
  TEST_ASSERT_FALSE(r.state);
}

// ---------------------------------------------------------------------------
// Pump safety
// ---------------------------------------------------------------------------
PumpSafetyInput safeInput() {
  PumpSafetyInput in;
  in.desiredOn = true;
  in.soilValid = true;
  in.tankOk = true;
  in.alreadyOn = false;
  in.nowMs = 10000;
  in.pumpOnSinceMs = 0;
  in.cooldownUntilMs = 0;
  in.maxRuntimeMs = 60000;
  return in;
}

void test_pump_starts_when_safe() {
  PumpSafetyOutput out = applyPumpSafety(safeInput());
  TEST_ASSERT_TRUE(out.pumpOn);
  TEST_ASSERT_FALSE(out.overrun);
}

void test_pump_blocked_by_invalid_soil() {
  PumpSafetyInput in = safeInput();
  in.soilValid = false;
  PumpSafetyOutput out = applyPumpSafety(in);
  TEST_ASSERT_FALSE(out.pumpOn);
  TEST_ASSERT_EQUAL(PumpBlockReason::InvalidSoil, out.blockedReason);
}

void test_pump_blocked_by_tank() {
  PumpSafetyInput in = safeInput();
  in.tankOk = false;
  PumpSafetyOutput out = applyPumpSafety(in);
  TEST_ASSERT_FALSE(out.pumpOn);
  TEST_ASSERT_EQUAL(PumpBlockReason::TankEmpty, out.blockedReason);
}

void test_pump_blocked_by_cooldown() {
  PumpSafetyInput in = safeInput();
  in.nowMs = 5000;
  in.cooldownUntilMs = 8000;
  PumpSafetyOutput out = applyPumpSafety(in);
  TEST_ASSERT_FALSE(out.pumpOn);
  TEST_ASSERT_EQUAL(PumpBlockReason::Cooldown, out.blockedReason);
}

void test_cooldown_does_not_interrupt_running_pump() {
  PumpSafetyInput in = safeInput();
  in.alreadyOn = true;
  in.pumpOnSinceMs = 1000;
  in.nowMs = 5000;
  in.cooldownUntilMs = 8000;
  PumpSafetyOutput out = applyPumpSafety(in);
  TEST_ASSERT_TRUE(out.pumpOn);
}

void test_pump_max_runtime_overrun() {
  PumpSafetyInput in = safeInput();
  in.alreadyOn = true;
  in.pumpOnSinceMs = 1000;
  in.nowMs = 62000;
  in.maxRuntimeMs = 60000;
  PumpSafetyOutput out = applyPumpSafety(in);
  TEST_ASSERT_FALSE(out.pumpOn);
  TEST_ASSERT_TRUE(out.overrun);
  TEST_ASSERT_EQUAL(PumpBlockReason::MaxRuntime, out.blockedReason);
}

void test_pump_millis_wrap_around() {
  PumpSafetyInput in = safeInput();
  in.alreadyOn = true;
  in.pumpOnSinceMs = 0xFFFFFF00u;
  in.nowMs = 0x00000100u;  // 512 ms later across the wrap
  in.maxRuntimeMs = 60000;
  PumpSafetyOutput out = applyPumpSafety(in);
  TEST_ASSERT_TRUE(out.pumpOn);
  TEST_ASSERT_FALSE(out.overrun);
}

// ---------------------------------------------------------------------------
// Full automation
// ---------------------------------------------------------------------------
AutomationInput baseInput() {
  AutomationInput in;
  in.soilMoisture = 45.0f;
  in.soilValid = true;
  in.temperature = 25.0f;
  in.temperatureValid = true;
  in.lightLux = 600.0f;
  in.lightValid = true;
  in.tankOk = true;
  in.emergencyStop = false;
  in.manualMode = false;
  in.nowMs = 10000;
  in.pumpOnSinceMs = 0;
  in.cooldownUntilMs = 0;
  return in;
}

AutomationConfig defaultConfig() {
  AutomationConfig c;
  c.pumpMaxRuntimeMs = 300000;
  c.pumpCooldownMs = 120000;
  return c;
}

void test_automation_starts_irrigation_on_dry_soil() {
  AutomationInput in = baseInput();
  in.soilMoisture = 20.0f;
  AutomationOutput out = evaluateAutomation(in, defaultConfig(), ActuatorStates{});
  TEST_ASSERT_TRUE(out.actuators.pump);
}

void test_automation_hysteresis_keeps_pump_on() {
  AutomationInput in = baseInput();
  in.soilMoisture = 50.0f;
  ActuatorStates current;
  current.pump = true;
  in.pumpOnSinceMs = 9000;
  AutomationOutput out = evaluateAutomation(in, defaultConfig(), current);
  TEST_ASSERT_TRUE(out.actuators.pump);
}

void test_automation_stops_irrigation_when_wet() {
  AutomationInput in = baseInput();
  in.soilMoisture = 70.0f;
  ActuatorStates current;
  current.pump = true;
  in.pumpOnSinceMs = 9000;
  AutomationOutput out = evaluateAutomation(in, defaultConfig(), current);
  TEST_ASSERT_FALSE(out.actuators.pump);
}

void test_automation_fan_and_grow_light() {
  AutomationInput in = baseInput();
  in.temperature = 35.0f;
  in.lightLux = 100.0f;
  AutomationOutput out = evaluateAutomation(in, defaultConfig(), ActuatorStates{});
  TEST_ASSERT_TRUE(out.actuators.fan);
  TEST_ASSERT_TRUE(out.actuators.growLight);
}

void test_automation_emergency_stop_wins() {
  AutomationInput in = baseInput();
  in.emergencyStop = true;
  in.soilMoisture = 5.0f;
  in.manualMode = true;
  in.manualStates = ActuatorStates{true, true, true};
  AutomationOutput out = evaluateAutomation(in, defaultConfig(), ActuatorStates{true, true, true});
  TEST_ASSERT_FALSE(out.actuators.pump);
  TEST_ASSERT_FALSE(out.actuators.fan);
  TEST_ASSERT_FALSE(out.actuators.growLight);
}

void test_automation_manual_not_overridden() {
  AutomationInput in = baseInput();
  in.manualMode = true;
  in.manualStates = ActuatorStates{false, false, true};
  in.soilMoisture = 5.0f;      // would trigger pump in auto mode
  in.temperature = 40.0f;      // would trigger fan in auto mode
  in.lightLux = 1200.0f;       // would turn grow light off in auto mode
  AutomationOutput out = evaluateAutomation(in, defaultConfig(), ActuatorStates{});
  TEST_ASSERT_FALSE(out.actuators.pump);
  TEST_ASSERT_FALSE(out.actuators.fan);
  TEST_ASSERT_TRUE(out.actuators.growLight);
}

void test_automation_manual_pump_still_safety_checked() {
  AutomationInput in = baseInput();
  in.manualMode = true;
  in.manualStates = ActuatorStates{true, false, false};
  in.soilValid = false;
  AutomationOutput out = evaluateAutomation(in, defaultConfig(), ActuatorStates{});
  TEST_ASSERT_FALSE(out.actuators.pump);
  TEST_ASSERT_EQUAL(PumpBlockReason::InvalidSoil, out.pumpBlockedReason);
}

void test_automation_invalid_reading_stops_pump() {
  AutomationInput in = baseInput();
  in.soilValid = false;
  in.soilMoisture = NAN;
  ActuatorStates current;
  current.pump = true;
  in.pumpOnSinceMs = 9000;
  AutomationOutput out = evaluateAutomation(in, defaultConfig(), current);
  TEST_ASSERT_FALSE(out.actuators.pump);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_soil_moisture_mapping);
  RUN_TEST(test_soil_moisture_clamped);
  RUN_TEST(test_soil_adc_validity);
  RUN_TEST(test_lux_estimate_monotonic);
  RUN_TEST(test_dht_validation);
  RUN_TEST(test_hysteresis_low_activates);
  RUN_TEST(test_hysteresis_deadband_keeps_state);
  RUN_TEST(test_hysteresis_high_deactivates);
  RUN_TEST(test_hysteresis_high_side_for_temperature);
  RUN_TEST(test_hysteresis_invalid_forces_off);
  RUN_TEST(test_pump_starts_when_safe);
  RUN_TEST(test_pump_blocked_by_invalid_soil);
  RUN_TEST(test_pump_blocked_by_tank);
  RUN_TEST(test_pump_blocked_by_cooldown);
  RUN_TEST(test_cooldown_does_not_interrupt_running_pump);
  RUN_TEST(test_pump_max_runtime_overrun);
  RUN_TEST(test_pump_millis_wrap_around);
  RUN_TEST(test_automation_starts_irrigation_on_dry_soil);
  RUN_TEST(test_automation_hysteresis_keeps_pump_on);
  RUN_TEST(test_automation_stops_irrigation_when_wet);
  RUN_TEST(test_automation_fan_and_grow_light);
  RUN_TEST(test_automation_emergency_stop_wins);
  RUN_TEST(test_automation_manual_not_overridden);
  RUN_TEST(test_automation_manual_pump_still_safety_checked);
  RUN_TEST(test_automation_invalid_reading_stops_pump);
  return UNITY_END();
}
