#include "mqtt_manager.h"

#include <cstring>

MqttManager* MqttManager::instance_ = nullptr;

void MqttManager::begin() {
  instance_ = this;
  client_.setServer(MQTT_HOST, MQTT_PORT);
  client_.setBufferSize(MQTT_MAX_PACKET_SIZE);
  client_.setKeepAlive(15);
  client_.setSocketTimeout(5);
  client_.setCallback(onMessageStatic);
}

bool MqttManager::connected() { return client_.connected(); }

void MqttManager::ensureConnected(uint32_t nowMs) {
  if (client_.connected()) {
    retryDelayMs_ = MQTT_RETRY_BASE_MS;
    return;
  }
  if (static_cast<int32_t>(nowMs - nextRetryMs_) < 0) return;

  Serial.printf("[MQTT] connecting to %s:%d ...\n", MQTT_HOST, MQTT_PORT);
  const bool ok = client_.connect(MQTT_CLIENT_ID, MQTT_USERNAME, MQTT_PASSWORD, TOPIC_STATUS, 1,
                                  true, "{\"device_id\":\"node1\",\"online\":false}");
  if (ok) {
    Serial.println("[MQTT] connected");
    retryDelayMs_ = MQTT_RETRY_BASE_MS;
    client_.subscribe(TOPIC_CONTROL, 1);
  } else {
    Serial.printf("[MQTT] connect failed rc=%d, retry in %lu ms\n", client_.state(),
                  static_cast<unsigned long>(retryDelayMs_));
    nextRetryMs_ = nowMs + retryDelayMs_;
    retryDelayMs_ *= 2;
    if (retryDelayMs_ > MQTT_RETRY_MAX_MS) retryDelayMs_ = MQTT_RETRY_MAX_MS;
  }
}

void MqttManager::loop() {
  client_.loop();
}

void MqttManager::onMessageStatic(char* topic, byte* payload, unsigned int length) {
  if (instance_ != nullptr) instance_->onMessage(topic, payload, length);
}

void MqttManager::onMessage(char* topic, byte* payload, unsigned int length) {
  if (strcmp(topic, TOPIC_CONTROL) != 0) return;

  JsonDocument doc;
  const DeserializationError error = deserializeJson(doc, payload, length);
  if (error) {
    Serial.printf("[MQTT] invalid command JSON: %s\n", error.c_str());
    return;
  }

  CommandMessage command;
  const char* commandId = doc["command_id"] | "";
  const char* type = doc["type"] | "";
  if (commandId[0] == '\0' || type[0] == '\0') {
    Serial.println("[MQTT] command rejected: missing command_id or type");
    return;
  }
  if (isDuplicate(commandId)) {
    Serial.printf("[MQTT] duplicate command ignored: %s\n", commandId);
    return;
  }

  strncpy(command.commandId, commandId, sizeof(command.commandId) - 1);
  strncpy(command.type, type, sizeof(command.type) - 1);
  strncpy(command.actuator, doc["actuator"] | "", sizeof(command.actuator) - 1);
  strncpy(command.action, doc["action"] | "", sizeof(command.action) - 1);
  strncpy(command.mode, doc["mode"] | "", sizeof(command.mode) - 1);
  command.emergency = doc["emergency"] | false;

  if (doc["thresholds"].is<JsonObject>()) {
    JsonObject thresholds = doc["thresholds"];
    if (thresholds["soil_on"].is<float>()) { command.hasSoilOn = true; command.soilOn = thresholds["soil_on"]; }
    if (thresholds["soil_off"].is<float>()) { command.hasSoilOff = true; command.soilOff = thresholds["soil_off"]; }
    if (thresholds["temperature_on"].is<float>()) { command.hasTempOn = true; command.tempOn = thresholds["temperature_on"]; }
    if (thresholds["temperature_off"].is<float>()) { command.hasTempOff = true; command.tempOff = thresholds["temperature_off"]; }
    if (thresholds["light_on"].is<float>()) { command.hasLightOn = true; command.lightOn = thresholds["light_on"]; }
    if (thresholds["light_off"].is<float>()) { command.hasLightOff = true; command.lightOff = thresholds["light_off"]; }
    if (thresholds["pump_max_runtime_s"].is<uint32_t>()) { command.hasMaxRuntime = true; command.maxRuntimeMs = thresholds["pump_max_runtime_s"].as<uint32_t>() * 1000UL; }
    if (thresholds["pump_cooldown_s"].is<uint32_t>()) { command.hasCooldown = true; command.cooldownMs = thresholds["pump_cooldown_s"].as<uint32_t>() * 1000UL; }
  }

  command.valid = true;
  if (!enqueue(command)) {
    Serial.println("[MQTT] command queue full, dropping command");
    return;
  }
  rememberCommand(commandId);
  Serial.printf("[MQTT] command queued: %s type=%s\n", commandId, type);
}

bool MqttManager::isDuplicate(const char* commandId) {
  for (uint8_t i = 0; i < kDedupSize; ++i) {
    if (strncmp(seenCommands_[i], commandId, sizeof(seenCommands_[i])) == 0) return true;
  }
  return false;
}

void MqttManager::rememberCommand(const char* commandId) {
  strncpy(seenCommands_[seenIndex_], commandId, sizeof(seenCommands_[0]) - 1);
  seenCommands_[seenIndex_][sizeof(seenCommands_[0]) - 1] = '\0';
  seenIndex_ = (seenIndex_ + 1) % kDedupSize;
}

bool MqttManager::enqueue(const CommandMessage& command) {
  if (queueCount_ >= kQueueSize) return false;
  queue_[queueTail_] = command;
  queueTail_ = (queueTail_ + 1) % kQueueSize;
  queueCount_++;
  return true;
}

bool MqttManager::takeCommand(CommandMessage& out) {
  if (queueCount_ == 0) return false;
  out = queue_[queueHead_];
  queueHead_ = (queueHead_ + 1) % kQueueSize;
  queueCount_--;
  return true;
}

bool MqttManager::publishJson(const char* topic, JsonDocument& doc, bool retained) {
  if (!client_.connected()) return false;
  char buffer[MQTT_MAX_PACKET_SIZE];
  const size_t length = serializeJson(doc, buffer, sizeof(buffer));
  return client_.publish(topic, reinterpret_cast<const uint8_t*>(buffer), length, retained);
}

bool MqttManager::publishTelemetry(const SensorSnapshot& snapshot, const char* timestamp,
                                   uint32_t uptimeMs) {
  JsonDocument doc;
  doc["device_id"] = DEVICE_ID;
  if (snapshot.temperatureOk) doc["temperature"] = round(snapshot.temperature * 10) / 10.0;
  else doc["temperature"] = nullptr;
  if (snapshot.humidityOk) doc["humidity"] = round(snapshot.humidity * 10) / 10.0;
  else doc["humidity"] = nullptr;
  if (snapshot.soilOk) doc["soil_moisture"] = round(snapshot.soilMoisture * 10) / 10.0;
  else doc["soil_moisture"] = nullptr;
  if (snapshot.lightOk) doc["light_intensity"] = round(snapshot.lightLux);
  else doc["light_intensity"] = nullptr;
  doc["timestamp"] = timestamp;
  doc["firmware_version"] = FIRMWARE_VERSION;
  doc["uptime_ms"] = uptimeMs;

  JsonArray faults = doc["faults"].to<JsonArray>();
  if (!snapshot.soilOk) faults.add("soil_moisture");
  if (!snapshot.temperatureOk) faults.add("temperature");
  if (!snapshot.humidityOk) faults.add("humidity");
  if (!snapshot.lightOk) faults.add("light_intensity");

  return publishJson(TOPIC_TELEMETRY, doc);
}

bool MqttManager::publishStatus(bool online, const char* timestamp, const char* ipAddress,
                                int rssi, uint32_t uptimeMs) {
  JsonDocument doc;
  doc["device_id"] = DEVICE_ID;
  doc["online"] = online;
  doc["ip_address"] = ipAddress;
  doc["rssi"] = rssi;
  doc["firmware_version"] = FIRMWARE_VERSION;
  doc["uptime_ms"] = uptimeMs;
  doc["timestamp"] = timestamp;
  return publishJson(TOPIC_STATUS, doc, true);
}

bool MqttManager::publishAlert(const char* severity, const char* code, const char* message,
                               const char* timestamp) {
  JsonDocument doc;
  doc["device_id"] = DEVICE_ID;
  doc["severity"] = severity;
  doc["code"] = code;
  doc["message"] = message;
  doc["timestamp"] = timestamp;
  return publishJson(TOPIC_ALERTS, doc);
}

bool MqttManager::publishActuatorAck(const char* commandId, const char* actuator,
                                    const char* state, const char* status,
                                    const char* reason, const char* timestamp) {
  JsonDocument doc;
  doc["device_id"] = DEVICE_ID;
  doc["command_id"] = commandId;
  doc["actuator"] = actuator;
  doc["state"] = state;
  doc["status"] = status;
  if (reason != nullptr && reason[0] != '\0') doc["reason"] = reason;
  doc["timestamp"] = timestamp;
  return publishJson(TOPIC_ACTUATORS, doc);
}
