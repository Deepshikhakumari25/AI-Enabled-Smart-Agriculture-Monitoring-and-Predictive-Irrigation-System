#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WiFi.h>

#include "config.h"
#include "sensors.h"

// A command received on farm/<device>/control.
struct CommandMessage {
  char commandId[48] = {0};
  char type[16] = {0};       // actuator | mode | emergency | config
  char actuator[16] = {0};   // pump | fan | grow_light
  char action[8] = {0};      // on | off
  char mode[8] = {0};        // auto | manual
  bool emergency = false;
  bool hasSoilOn = false, hasSoilOff = false;
  bool hasTempOn = false, hasTempOff = false;
  bool hasLightOn = false, hasLightOff = false;
  bool hasMaxRuntime = false, hasCooldown = false;
  float soilOn = 0, soilOff = 0, tempOn = 0, tempOff = 0, lightOn = 0, lightOff = 0;
  uint32_t maxRuntimeMs = 0, cooldownMs = 0;
  bool valid = false;
};

class MqttManager {
 public:
  void begin();
  // Non-blocking reconnect with exponential backoff.
  void ensureConnected(uint32_t nowMs);
  void loop();
  bool connected();

  bool publishTelemetry(const SensorSnapshot& snapshot, const char* timestamp,
                        uint32_t uptimeMs);
  bool publishStatus(bool online, const char* timestamp, const char* ipAddress, int rssi,
                     uint32_t uptimeMs);
  bool publishAlert(const char* severity, const char* code, const char* message,
                    const char* timestamp);
  bool publishActuatorAck(const char* commandId, const char* actuator, const char* state,
                         const char* status, const char* reason, const char* timestamp);

  // Pops the next queued command. Returns false when the queue is empty.
  bool takeCommand(CommandMessage& out);

 private:
  static void onMessageStatic(char* topic, byte* payload, unsigned int length);
  void onMessage(char* topic, byte* payload, unsigned int length);
  bool isDuplicate(const char* commandId);
  void rememberCommand(const char* commandId);
  bool enqueue(const CommandMessage& command);
  bool publishJson(const char* topic, JsonDocument& doc, bool retained = false);

  WiFiClient wifiClient_;
  PubSubClient client_{wifiClient_};

  uint32_t nextRetryMs_ = 0;
  uint32_t retryDelayMs_ = MQTT_RETRY_BASE_MS;

  static const uint8_t kQueueSize = 4;
  CommandMessage queue_[kQueueSize];
  uint8_t queueHead_ = 0;
  uint8_t queueTail_ = 0;
  uint8_t queueCount_ = 0;

  static const uint8_t kDedupSize = 8;
  char seenCommands_[kDedupSize][48] = {};
  uint8_t seenIndex_ = 0;

  static MqttManager* instance_;
};
