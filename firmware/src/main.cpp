#include <Arduino.h>
#include <WiFi.h>
#include <time.h>

#include "automation.h"
#include "config.h"
#include "mqtt_manager.h"
#include "sensors.h"

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
SensorManager sensors;
MqttManager mqtt;

agri::AutomationConfig automationConfig;
agri::ActuatorStates actuatorStates;
agri::ActuatorStates manualStates;

bool manualMode = false;
bool emergencyStop = false;
bool estopButtonLatched = false;
uint32_t pumpOnSinceMs = 0;
uint32_t cooldownUntilMs = 0;
uint32_t lastManualCommandMs = 0;
uint32_t lastSensorMs = 0;
uint32_t lastAutomationMs = 0;
uint32_t lastStatusMs = 0;
uint32_t wifiRetryMs = 0;
bool timeSyncRequested = false;

SensorSnapshot lastSnapshot;
bool hasLastSnapshot = false;

bool alertSoilFault = false;
bool alertTempFault = false;
bool alertLightFault = false;
bool alertLowSoil = false;
bool alertHighTemp = false;

// Simulation-only injections for Wokwi scenario demos. Never used on hardware
// unless SIMULATION_INJECTION_ENABLED is set.
struct SimulationOverrides {
  bool soil = false, temperature = false, light = false;
  float soilValue = 0, temperatureValue = 0, lightValue = 0;
  bool soilFault = false, temperatureFault = false, lightFault = false;
};
SimulationOverrides simulation;

String serialBuffer;

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
bool timeSynced() {
  time_t now = time(nullptr);
  return now > 1700000000;  // after 2023-11: NTP has answered
}

void nowIso8601(char* buffer, size_t size) {
  time_t now = time(nullptr);
  struct tm timeInfo;
  if (!gmtime_r(&now, &timeInfo) || !timeSynced()) {
    snprintf(buffer, size, "1970-01-01T00:00:00Z");
    return;
  }
  strftime(buffer, size, "%Y-%m-%dT%H:%M:%SZ", &timeInfo);
}

void connectWifi(uint32_t nowMs) {
  if (WiFi.status() == WL_CONNECTED) return;
  if (static_cast<int32_t>(nowMs - wifiRetryMs) < 0) return;
  wifiRetryMs = nowMs + WIFI_RETRY_INTERVAL_MS;
  Serial.printf("[WiFi] connecting to %s ...\n", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  if (!timeSyncRequested) {
    configTime(NTP_GMT_OFFSET_SECONDS, NTP_DAYLIGHT_OFFSET_SECONDS, NTP_SERVER_1, NTP_SERVER_2);
    timeSyncRequested = true;
  }
}

void applyActuators() {
  const int inactive = RELAY_ACTIVE_LEVEL == HIGH ? LOW : HIGH;
  digitalWrite(PIN_PUMP_RELAY, actuatorStates.pump ? RELAY_ACTIVE_LEVEL : inactive);
  digitalWrite(PIN_FAN_RELAY, actuatorStates.fan ? RELAY_ACTIVE_LEVEL : inactive);
  digitalWrite(PIN_GROW_LIGHT_RELAY, actuatorStates.growLight ? RELAY_ACTIVE_LEVEL : inactive);
}

void updatePumpTimers(uint32_t nowMs) {
  static bool previousPump = false;
  if (actuatorStates.pump && !previousPump) {
    pumpOnSinceMs = nowMs;
  } else if (!actuatorStates.pump && previousPump) {
    cooldownUntilMs = nowMs + automationConfig.pumpCooldownMs;
  }
  previousPump = actuatorStates.pump;
}

// ---------------------------------------------------------------------------
// Alerts
// ---------------------------------------------------------------------------
void publishAlertOnce(bool& flag, bool condition, const char* severity, const char* code,
                      const char* message) {
  if (condition && !flag) {
    flag = true;
    char timestamp[32];
    nowIso8601(timestamp, sizeof(timestamp));
    mqtt.publishAlert(severity, code, message, timestamp);
    Serial.printf("[ALERT] %s: %s\n", code, message);
  } else if (!condition) {
    flag = false;
  }
}

void checkAlerts() {
  if (!hasLastSnapshot) return;
  publishAlertOnce(alertSoilFault, !lastSnapshot.soilOk, "critical", "SOIL_SENSOR_FAULT",
                   "Soil moisture sensor invalid or disconnected");
  publishAlertOnce(alertTempFault, !lastSnapshot.temperatureOk, "warning", "DHT22_FAULT",
                   "Temperature/humidity sensor read failed");
  publishAlertOnce(alertLightFault, !lastSnapshot.lightOk, "warning", "LDR_FAULT",
                   "Light sensor read failed");
  publishAlertOnce(alertLowSoil, lastSnapshot.soilOk && lastSnapshot.soilMoisture < 15.0f,
                   "critical", "SOIL_MOISTURE_CRITICAL", "Soil moisture below 15%");
  publishAlertOnce(alertHighTemp,
                   lastSnapshot.temperatureOk && lastSnapshot.temperature > 35.0f, "warning",
                   "TEMPERATURE_HIGH", "Temperature above 35 C");
}

// ---------------------------------------------------------------------------
// Sensor acquisition
// ---------------------------------------------------------------------------
void readSensors(uint32_t nowMs) {
  SensorSnapshot snapshot = sensors.read();

#if SIMULATION_INJECTION_ENABLED
  if (simulation.soil || simulation.soilFault) {
    if (simulation.soilFault) {
      snapshot.soilOk = false;
      snapshot.soilMoisture = NAN;
    } else {
      snapshot.soilOk = true;
      snapshot.soilMoisture = simulation.soilValue;
    }
  }
  if (simulation.temperature || simulation.temperatureFault) {
    if (simulation.temperatureFault) {
      snapshot.temperatureOk = false;
      snapshot.temperature = NAN;
      snapshot.humidityOk = false;
      snapshot.humidity = NAN;
    } else {
      snapshot.temperatureOk = true;
      snapshot.temperature = simulation.temperatureValue;
    }
  }
  if (simulation.light || simulation.lightFault) {
    if (simulation.lightFault) {
      snapshot.lightOk = false;
      snapshot.lightLux = NAN;
    } else {
      snapshot.lightOk = true;
      snapshot.lightLux = simulation.lightValue;
    }
  }
#endif

  lastSnapshot = snapshot;
  hasLastSnapshot = true;
  checkAlerts();

  char timestamp[32];
  nowIso8601(timestamp, sizeof(timestamp));
  mqtt.publishTelemetry(snapshot, timestamp, nowMs);
}

// ---------------------------------------------------------------------------
// Automation
// ---------------------------------------------------------------------------
void runAutomation(uint32_t nowMs) {
  // Manual mode expires if the broker stays unreachable: the local failsafe
  // then resumes automatic irrigation control.
  if (manualMode && !mqtt.connected() &&
      static_cast<uint32_t>(nowMs - lastManualCommandMs) > MANUAL_OVERRIDE_TIMEOUT_MS) {
    manualMode = false;
    Serial.println("[AUTO] manual override expired, back to automatic mode");
    char timestamp[32];
    nowIso8601(timestamp, sizeof(timestamp));
    mqtt.publishAlert("warning", "MANUAL_OVERRIDE_TIMEOUT",
                      "Manual mode expired while MQTT was disconnected", timestamp);
  }

  agri::AutomationInput input;
  input.soilMoisture = lastSnapshot.soilMoisture;
  input.soilValid = hasLastSnapshot && lastSnapshot.soilOk;
  input.temperature = lastSnapshot.temperature;
  input.temperatureValid = hasLastSnapshot && lastSnapshot.temperatureOk;
  input.lightLux = lastSnapshot.lightLux;
  input.lightValid = hasLastSnapshot && lastSnapshot.lightOk;
  input.tankOk = true;  // tank extension not wired in this build
  input.emergencyStop = emergencyStop;
  input.manualMode = manualMode;
  input.manualStates = manualStates;
  input.nowMs = nowMs;
  input.pumpOnSinceMs = pumpOnSinceMs;
  input.cooldownUntilMs = cooldownUntilMs;

  const agri::ActuatorStates previous = actuatorStates;
  const agri::AutomationOutput output = agri::evaluateAutomation(input, automationConfig, previous);
  actuatorStates = output.actuators;

  if (output.pumpOverrun) {
    cooldownUntilMs = nowMs + automationConfig.pumpCooldownMs;
    Serial.println("[AUTO] pump maximum runtime reached - pump forced OFF");
    char timestamp[32];
    nowIso8601(timestamp, sizeof(timestamp));
    mqtt.publishAlert("critical", "PUMP_MAX_RUNTIME",
                      "Pump exceeded maximum runtime and was switched off", timestamp);
    manualStates.pump = false;
  }

  if (output.pumpBlockedReason != agri::PumpBlockReason::None && !previous.pump) {
    static agri::PumpBlockReason lastReason = agri::PumpBlockReason::None;
    if (output.pumpBlockedReason != lastReason) {
      Serial.printf("[AUTO] pump blocked: %s\n",
                    agri::pumpBlockReasonText(output.pumpBlockedReason));
    }
    lastReason = output.pumpBlockedReason;
  }

  if (previous.pump != actuatorStates.pump || previous.fan != actuatorStates.fan ||
      previous.growLight != actuatorStates.growLight) {
    Serial.printf("[ACT] pump=%d fan=%d grow_light=%d (%s)\n", actuatorStates.pump,
                  actuatorStates.fan, actuatorStates.growLight,
                  manualMode ? "manual" : "auto");
  }

  applyActuators();
  updatePumpTimers(nowMs);
}

// ---------------------------------------------------------------------------
// Command handling
// ---------------------------------------------------------------------------
void handleCommand(const CommandMessage& command) {
  char timestamp[32];
  nowIso8601(timestamp, sizeof(timestamp));
  lastManualCommandMs = millis();

  if (strcmp(command.type, "mode") == 0) {
    if (strcmp(command.mode, "manual") == 0) {
      manualMode = true;
      manualStates = actuatorStates;
      mqtt.publishActuatorAck(command.commandId, "all", "manual", "ack", "manual mode", timestamp);
    } else if (strcmp(command.mode, "auto") == 0) {
      manualMode = false;
      mqtt.publishActuatorAck(command.commandId, "all", "auto", "ack", "automatic mode", timestamp);
    } else {
      mqtt.publishActuatorAck(command.commandId, "all", "unknown", "rejected",
                             "invalid mode", timestamp);
    }
    return;
  }

  if (strcmp(command.type, "emergency") == 0) {
    if (strcmp(command.action, "clear") == 0) {
      emergencyStop = false;
      estopButtonLatched = false;
      mqtt.publishActuatorAck(command.commandId, "all", "off", "ack", "emergency cleared",
                             timestamp);
    } else {
      emergencyStop = true;
      mqtt.publishActuatorAck(command.commandId, "all", "off", "ack", "emergency stop", timestamp);
    }
    return;
  }

  if (strcmp(command.type, "config") == 0) {
    if (command.hasSoilOn) automationConfig.soilOnThreshold = command.soilOn;
    if (command.hasSoilOff) automationConfig.soilOffThreshold = command.soilOff;
    if (command.hasTempOn) automationConfig.tempOnThreshold = command.tempOn;
    if (command.hasTempOff) automationConfig.tempOffThreshold = command.tempOff;
    if (command.hasLightOn) automationConfig.lightOnThreshold = command.lightOn;
    if (command.hasLightOff) automationConfig.lightOffThreshold = command.lightOff;
    if (command.hasMaxRuntime) automationConfig.pumpMaxRuntimeMs = command.maxRuntimeMs;
    if (command.hasCooldown) automationConfig.pumpCooldownMs = command.cooldownMs;
    mqtt.publishActuatorAck(command.commandId, "all", "config", "ack", "thresholds applied",
                           timestamp);
    Serial.println("[CFG] automation thresholds updated from backend");
    return;
  }

  if (strcmp(command.type, "actuator") == 0) {
    const bool on = strcmp(command.action, "on") == 0;
    if (!manualMode) {
      mqtt.publishActuatorAck(command.commandId, command.actuator, on ? "on" : "off", "rejected",
                             "device is in automatic mode", timestamp);
      return;
    }
    if (strcmp(command.actuator, "pump") == 0) manualStates.pump = on;
    else if (strcmp(command.actuator, "fan") == 0) manualStates.fan = on;
    else if (strcmp(command.actuator, "grow_light") == 0) manualStates.growLight = on;
    else {
      mqtt.publishActuatorAck(command.commandId, command.actuator, "unknown", "rejected",
                             "unknown actuator", timestamp);
      return;
    }
    mqtt.publishActuatorAck(command.commandId, command.actuator, on ? "on" : "off", "ack",
                           "manual command accepted", timestamp);
    return;
  }

  mqtt.publishActuatorAck(command.commandId, "all", "unknown", "rejected", "unsupported type",
                         timestamp);
}

// ---------------------------------------------------------------------------
// Serial scenario console (Wokwi demo support)
// ---------------------------------------------------------------------------
void printHelp() {
  Serial.println("[CONSOLE] status | mode auto|manual | pump on|off | fan on|off | light on|off");
  Serial.println("[CONSOLE] estop stop|clear | sim soil <pct>|fault|clear | sim temp <C>|fault|clear");
  Serial.println("[CONSOLE] sim light <lux>|fault|clear | sim scenario dry|moderate|wet|hot|cold|dark|bright|sensor-fault|clear");
}

void clearSimulation() { simulation = SimulationOverrides(); }

void applyScenario(const String& name) {
  clearSimulation();
#if SIMULATION_INJECTION_ENABLED
  if (name == "dry") { simulation.soil = true; simulation.soilValue = 18.0f; }
  else if (name == "moderate") { simulation.soil = true; simulation.soilValue = 45.0f; }
  else if (name == "wet") { simulation.soil = true; simulation.soilValue = 78.0f; }
  else if (name == "hot") { simulation.temperature = true; simulation.temperatureValue = 36.0f; }
  else if (name == "cold") { simulation.temperature = true; simulation.temperatureValue = 16.0f; }
  else if (name == "dark") { simulation.light = true; simulation.lightValue = 80.0f; }
  else if (name == "bright") { simulation.light = true; simulation.lightValue = 1200.0f; }
  else if (name == "sensor-fault") { simulation.soilFault = true; simulation.temperatureFault = true; }
  else if (name == "clear") { /* already cleared */ }
  else { Serial.println("[CONSOLE] unknown scenario"); return; }
  Serial.printf("[SIM] scenario '%s' applied (simulated values, not hardware)\n", name.c_str());
#else
  Serial.println("[CONSOLE] simulation injection is disabled in this build");
#endif
}

void handleSerialCommand(String line) {
  line.trim();
  if (line.isEmpty()) return;
#if SIMULATION_INJECTION_ENABLED
  int space1 = line.indexOf(' ');
  const String cmd = space1 < 0 ? line : line.substring(0, space1);
  String rest = space1 < 0 ? "" : line.substring(space1 + 1);
  rest.trim();

  if (cmd == "help") { printHelp(); return; }
  if (cmd == "status") {
    Serial.printf("[STATUS] soil=%.1f%% temp=%.1fC light=%.0flux pump=%d fan=%d grow=%d mode=%s estop=%d mqtt=%d\n",
                  lastSnapshot.soilMoisture, lastSnapshot.temperature, lastSnapshot.lightLux,
                  actuatorStates.pump, actuatorStates.fan, actuatorStates.growLight,
                  manualMode ? "manual" : "auto", emergencyStop, mqtt.connected());
    return;
  }
  if (cmd == "estop") {
    emergencyStop = rest != "clear";
    if (rest == "clear") estopButtonLatched = false;
    Serial.printf("[CONSOLE] emergency stop %s\n", emergencyStop ? "ACTIVE" : "cleared");
    return;
  }
  if (cmd == "mode") {
    manualMode = (rest == "manual");
    if (manualMode) manualStates = actuatorStates;
    lastManualCommandMs = millis();
    Serial.printf("[CONSOLE] mode=%s\n", manualMode ? "manual" : "auto");
    return;
  }
  if (cmd == "sim") {
    const int space2 = rest.indexOf(' ');
    const String what = space2 < 0 ? rest : rest.substring(0, space2);
    String value = space2 < 0 ? "" : rest.substring(space2 + 1);
    value.trim();
    if (what == "scenario") { applyScenario(value); return; }
    if (what == "clear") { clearSimulation(); Serial.println("[SIM] overrides cleared"); return; }
    if (what == "soil") {
      if (value == "fault") { simulation.soilFault = true; simulation.soil = false; }
      else if (value == "clear") { simulation.soilFault = false; simulation.soil = false; }
      else { simulation.soil = true; simulation.soilFault = false; simulation.soilValue = value.toFloat(); }
    } else if (what == "temp") {
      if (value == "fault") { simulation.temperatureFault = true; simulation.temperature = false; }
      else if (value == "clear") { simulation.temperatureFault = false; simulation.temperature = false; }
      else { simulation.temperature = true; simulation.temperatureFault = false; simulation.temperatureValue = value.toFloat(); }
    } else if (what == "light") {
      if (value == "fault") { simulation.lightFault = true; simulation.light = false; }
      else if (value == "clear") { simulation.lightFault = false; simulation.light = false; }
      else { simulation.light = true; simulation.lightFault = false; simulation.lightValue = value.toFloat(); }
    } else {
      Serial.println("[CONSOLE] usage: sim soil|temp|light <value>|fault|clear");
      return;
    }
    Serial.printf("[SIM] %s=%s (simulated)\n", what.c_str(), value.c_str());
    return;
  }
  if (cmd == "pump" || cmd == "fan" || cmd == "light") {
    const bool on = rest == "on";
    manualMode = true;
    lastManualCommandMs = millis();
    manualStates = actuatorStates;
    if (cmd == "pump") manualStates.pump = on;
    else if (cmd == "fan") manualStates.fan = on;
    else manualStates.growLight = on;
    Serial.printf("[CONSOLE] manual %s %s\n", cmd.c_str(), on ? "on" : "off");
    return;
  }
  printHelp();
#else
  Serial.println("[CONSOLE] serial injection disabled");
#endif
}

void pollSerialConsole() {
  while (Serial.available()) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\n' || c == '\r') {
      if (!serialBuffer.isEmpty()) {
        handleSerialCommand(serialBuffer);
        serialBuffer = "";
      }
    } else if (serialBuffer.length() < 120) {
      serialBuffer += c;
    }
  }
}

// ---------------------------------------------------------------------------
// Emergency stop button
// ---------------------------------------------------------------------------
void pollEmergencyButton(uint32_t nowMs) {
  static bool lastReading = HIGH;
  static uint32_t lastChangeMs = 0;
  const bool reading = digitalRead(PIN_EMERGENCY_STOP);
  if (reading != lastReading) {
    lastChangeMs = nowMs;
    lastReading = reading;
  }
  if (static_cast<uint32_t>(nowMs - lastChangeMs) > 50 && reading == LOW && !estopButtonLatched) {
    estopButtonLatched = true;
    emergencyStop = true;
    Serial.println("[ESTOP] physical button pressed - all actuators OFF (latched)");
  }
}

// ---------------------------------------------------------------------------
// Arduino entry points
// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println();
  Serial.println("=====================================================");
  Serial.println(" AI Smart Agriculture Node - ESP32 (Wokwi virtual)");
  Serial.println(" firmware " FIRMWARE_VERSION " device " DEVICE_ID);
  Serial.println("=====================================================");

  pinMode(PIN_PUMP_RELAY, OUTPUT);
  pinMode(PIN_FAN_RELAY, OUTPUT);
  pinMode(PIN_GROW_LIGHT_RELAY, OUTPUT);
  pinMode(PIN_EMERGENCY_STOP, INPUT_PULLUP);
  applyActuators();

  sensors.begin();
  mqtt.begin();
  connectWifi(millis());

  automationConfig.pumpMaxRuntimeMs = PUMP_MAX_RUNTIME_MS;
  automationConfig.pumpCooldownMs = PUMP_COOLDOWN_MS;
  automationConfig.soilOnThreshold = SOIL_ON_THRESHOLD;
  automationConfig.soilOffThreshold = SOIL_OFF_THRESHOLD;
  automationConfig.tempOnThreshold = TEMP_ON_THRESHOLD;
  automationConfig.tempOffThreshold = TEMP_OFF_THRESHOLD;
  automationConfig.lightOnThreshold = LIGHT_ON_THRESHOLD;
  automationConfig.lightOffThreshold = LIGHT_OFF_THRESHOLD;

  printHelp();
}

void loop() {
  const uint32_t now = millis();
  pollSerialConsole();
  connectWifi(now);
  if (WiFi.status() == WL_CONNECTED) {
    mqtt.ensureConnected(now);
    mqtt.loop();

    // Publish the online state immediately after (re)connecting instead of
    // waiting for the periodic status interval. The retained last-will
    // message would otherwise show the device as offline for up to 30 s.
    static bool wasMqttConnected = false;
    const bool mqttNowConnected = mqtt.connected();
    if (mqttNowConnected && !wasMqttConnected) {
      char timestamp[32];
      nowIso8601(timestamp, sizeof(timestamp));
      mqtt.publishStatus(true, timestamp, WiFi.localIP().toString().c_str(), WiFi.RSSI(),
                         now);
      lastStatusMs = now;
    }
    wasMqttConnected = mqttNowConnected;
  }

  CommandMessage command;
  while (mqtt.takeCommand(command)) {
    handleCommand(command);
  }

  pollEmergencyButton(now);

  if (static_cast<uint32_t>(now - lastSensorMs) >= SENSOR_INTERVAL_MS) {
    lastSensorMs = now;
    readSensors(now);
  }

  if (static_cast<uint32_t>(now - lastAutomationMs) >= AUTOMATION_INTERVAL_MS) {
    lastAutomationMs = now;
    runAutomation(now);
  }

  if (mqtt.connected() && static_cast<uint32_t>(now - lastStatusMs) >= MQTT_STATUS_INTERVAL_MS) {
    lastStatusMs = now;
    char timestamp[32];
    nowIso8601(timestamp, sizeof(timestamp));
    mqtt.publishStatus(true, timestamp, WiFi.localIP().toString().c_str(), WiFi.RSSI(), now);
  }

  delay(5);
}
